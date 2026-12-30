"""Compile a minimax policy for arbitrary feasible or infeasible instruments.

This compiler reads program weights, never the test journal or target generator.
Its 75 possible states of nature are sets of compatible counterexamples.
They need not correspond to realizable instruments. The separate lower
certificate uses only real instruments.
"""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from time import process_time
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_rank import PROGRAMS, dot, weights
from algofoundry.routed import require
from bench.routed_train import pack

MODEL = Path("model/quiet-game.zlib")
CODES = tuple(product((-1,0,1),repeat=6))
PROFILES = tuple(product((0,1),repeat=6))
ORDER = {(a,b) for a in (0,2,4) for b in (1,3,5) if a+b<=5}
UNIT = [tuple(int(i==j) for i in range(6)) for j in range(6)]
INDEX = tuple(j for j,w in enumerate(PROGRAMS) if all(w[a]>w[b] for a,b in ORDER))
ACTIONS = tuple(PROGRAMS[j] for j in INDEX)
ALL = (1<<len(INDEX))-1


def members(x):
    while x:
        first = x & -x
        yield first.bit_length()-1
        x ^= first


def diff(x,y):
    return tuple(i-j for i,j in zip(x,y,strict=True))


@lru_cache(None)
def passes(d):
    return sum(1<<j for j,w in enumerate(ACTIONS) if dot(d,w)>0)


def private(x):
    """For each flag, compare the symbol to all disjoint private alternatives."""
    eligible = ALL
    for a,b in ORDER:
        if x[a]:
            eligible &= passes(diff(x,UNIT[b]))
        if x[b]:
            eligible &= passes(diff(UNIT[a],x))
    return eligible


def maximal():
    """Every real requirement is in at least one maximal set, jointly with
    all other requirements of the same library-feasible instrument.
    """
    constraints = {x:private(x) for x in PROFILES}
    possible = [set() for _ in INDEX]
    for x,y in product(PROFILES,repeat=2):
        if y[0] or (x[0] and any(x[1::2])) or (x[1] and y[2]):
            continue
        if not any(x[a] and y[b] for a,b in ORDER):
            continue
        d = diff(x,y)
        for i in members(constraints[x] & constraints[y] & passes(d)):
            possible[i].add(d)
    # Pick just one representative for each distinct maximal set.
    keep = []
    for i in sorted(range(len(possible)),key=lambda j:-len(possible[j])):
        if not any(possible[i]<=possible[j] for j in keep):
            keep.append(i)
    return [(i,frozenset(possible[i])) for i in sorted(keep)]


def tests(sets):
    """Each question here is a possible failed comparison from the verifier."""
    union = sorted(frozenset().union(*sets))
    masks = [(sum(1<<j for j,s in enumerate(sets) if d in s),passes(d),d) for d in union]
    return sorted(masks,key=lambda q:(-q[0].bit_count(),q[1].bit_count(),q[2]))


def game(sets):
    """Bit mask of proposals that guarantee termination within a budget.

    Empty states are refutations. If a reply can lead to an unsolvable
    subproblem, a safe proposal MUST pass its inequality. Conversely, if
    it passes all such inequalities, every possible rejection is safe.
    """
    replies = tests(sets)
    direct = []
    for ds in sets:
        live = ALL
        for d in ds:
            live &= passes(d)
        require(live,"infeasible witness")
        direct.append(live)

    @lru_cache(None)
    def options(state,k):
        if state==0:
            return ALL
        if k==0:
            return 0
        if k==1:
            good = ALL
            for j in members(state):
                good &= direct[j]
                if not good:
                    break
            return good
        good = ALL
        for support,accepted,_ in replies:
            if not good & ~accepted:
                continue
            following = state & support
            if following and not options(following,k-1):
                good &= accepted
                if not good:
                    break
        return good
    return replies,options


def policy(replies,options,start,prior):
    """Use the learned value only to choose among safe minimum-depth moves."""
    table = {}
    def choose(s,budget):
        if s in table:
            require(table[s][0]<=budget,"inconsistent bound")
            return
        for depth in range(1,budget+1):
            safe = options(s,depth)
            if safe:
                break
        require(budget>0 and safe!=0,"uncovered state")
        j = max(members(safe),key=lambda i:prior[INDEX[i]])
        table[s] = (depth,ACTIONS[j])
        for mask,yes,_ in replies:
            if not (yes>>j)&1 and s&mask:
                require(s&mask!=s,"no information")
                choose(s&mask,depth-1)
    choose(start,7)
    return [(format(s,"x"),*table[s]) for s in sorted(table)]


def compile_game():
    start = process_time()
    covers = maximal()
    replies,options = game([ds for _,ds in covers])
    root = (1<<len(covers))-1
    offered = [options(root,d).bit_count() for d in range(1,8)]
    require((len(INDEX),len(covers),len(replies))==(644,75,197),"universe changed")
    require(offered==[0]*6+[44],"wrong worst case")
    snapshot = weights()
    policies = {}
    for label,ranking in (("trained",snapshot["4"]),("frequency",snapshot["frequency"]),
                          ("simple",[0]*len(PROGRAMS))):
        rows = policy(replies,options,root,ranking)
        policies[label] = rows
        print(label,len(rows),"states",sorted(Counter(d for _,d,_ in rows).items()),
              "initial",rows[-1][2])
    result = dict(menu=[ACTIONS[i] for i,_ in covers],
                  replies=sorted((CODES.index(d),format(m,"x")) for m,_,d in replies),
                  policies=policies)
    print("Viable first proposals",offered,"cache",options.cache_info())
    print("Compilation process seconds",round(process_time()-start,4))
    options.cache_clear()
    return result


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not MODEL.exists(),"policy already exists")
    raw = pack(compile_game())
    if args.record:
        with MODEL.open("xb") as out:
            out.write(zlib.compress(raw,9))
    require(raw==zlib.decompress(MODEL.read_bytes()),"policy difference")
    print(MODEL,len(raw),MODEL.stat().st_size,sha256(raw).hexdigest())
