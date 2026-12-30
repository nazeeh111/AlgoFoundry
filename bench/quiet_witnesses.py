"""Construct tiny instruments witnessing the fixed and adaptive lower bounds.

The verifier can check the resulting proofs without any of the generation
heuristics, game solver, trained model or experimental data.
"""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from time import process_time
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.quiet_rank import dot
from bench.routed_train import pack
from bench.quiet_targets import directions
from bench.quiet_game import (ACTIONS, ALL, CODES, ORDER, PROFILES, UNIT, diff, game,
                              maximal, members, passes, private)

PROOF = Path("results/routed/game-witnesses.zlib")


def observations(groups):
    return frozenset(directions(dict(key=("witness",4,0),groups=groups)))


def common(requirements):
    live = ALL
    for d in requirements:
        live &= passes(d)
    return live


def side(x,parity):
    return next((i//2+1 for i in range(parity,6,2) if x[i]),4)


def two_sites():
    """Shared symbols are centered on B on the left, C on the right.

    A cross-site comparison can point only left to right. Either omit
    B alone on the left, or omit AC on the right. Every pair needed in
    the other direction then overlaps. Bounds on the right-hand scores
    determine which left-hand profiles to admit simultaneously.
    """
    patterns = [(x,private(x),side(x,0),side(x,1)) for x in PROFILES
                if not x[0] and sum(x)>=2]
    mapping = ((0,2,3,6,11,14),(0,4,5,12,7,14))
    found = {}
    checked = set()
    for i,w in enumerate(ACTIONS):
        available = [(x,a,b,dot(w,x)) for x,live,a,b in patterns if (live>>i)&1]
        for mode in range(2):
            left = [item for item in available if mode or not item[0][1]]
            right = [item for item in available if not mode or not item[0][2]]
            one = {w[1]} | {s for _,_,b,s in right if b==1 and s>w[1]}
            two = {w[3]} | {s for _,_,b,s in right if b==2 and s>w[3]}
            for t,u in product(sorted(one),sorted(two)):
                xs = [x for x,a,_,s in left if a>3 or (s>t and (a==3 or s>u))]
                ys = [y for y,_,b,s in right if b>2 or s<=(t if b==1 else u)]
                table = tuple(sorted({tuple(sorted(k for k,z in zip(mapping[h],x) if z))
                                      for h,part in enumerate((xs,ys)) for x in part}))
                if table not in checked:
                    checked.add(table)
                    ds = observations(table)
                    require(common(ds)>>i&1,"unexpected competition")
                    found.setdefault(ds,table)
    maximal_sets = []
    for ds in sorted(found,key=lambda d:(-len(d),sorted(d))):
        if not any(ds<=old for old in maximal_sets):
            maximal_sets.append(ds)
    return maximal_sets,[found[ds] for ds in maximal_sets]


def compatible_clique(program,goal):
    """Separate a missing menu item by assembling mutually compatible symbols.

    Try at most one cause per feature in each new symbol. Adjacent vertices
    pass every comparison between those two symbols. Private comparisons
    are checked before inserting a vertex. A clique is a legal book for
    the chosen program, since two lit sites use at most four events here.
    """
    choices = [[0]+[s for s in range(1,16) if s.bit_count()==a and s%2==b]
               for a in (1,2,3) for b in (1,0)]
    vertices = []
    for row in product(*choices):
        masks = tuple(sorted(v for v in row if v))
        if len(masks)<2 or any(not x&y for x in masks if x&1 for y in masks if not y&1):
            continue
        flags = tuple(int(v>0) for v in row)
        ok = private(flags)
        if (ok>>program)&1:
            vertices.append((masks,flags,ok))

    def compete(left,right):
        return any(a&1 and not a&b for a in left for b in right)
    n = len(vertices)
    adj = [0]*n
    allowed = {}
    for a,b in combinations(range(n),2):
        left,x,_ = vertices[a]
        right,y,_ = vertices[b]
        live = ALL
        if compete(left,right):
            live &= passes(diff(x,y))
        if compete(right,left):
            live &= passes(diff(y,x))
        if live>>program&1:
            adj[a] |= 1<<b
            adj[b] |= 1<<a
            allowed[a,b] = allowed[b,a] = live

    def visit(selected,add,drop,live):
        if live==goal:
            return tuple(sorted(vertices[j][0] for j in selected))
        if not add:
            return None
        pivot = max(members(add|drop),key=lambda j:((adj[j]&add).bit_count(),j))
        for j in members(add & ~adj[pivot]):
            feasible = live & vertices[j][2]
            for i in selected:
                feasible &= allowed[i,j]
            item = visit((*selected,j),add&adj[j],drop&adj[j],feasible)
            if item is not None:
                return item
            add ^= 1<<j
            drop |= 1<<j
        return None

    table = visit((),(1<<n)-1,0,ALL)
    require(table is not None and common(observations(table))==goal,"missing separation")
    for item in table:
        candidate = tuple(g for g in table if g!=item)
        if common(observations(candidate))==goal:
            table = candidate
    return table


def adversary(families):
    """An acyclic proof of failure with six paid submissions."""
    tests,can = game(families)
    root = (1<<len(families))-1
    require(can(root,6)==0,"lower bound failed")
    offset = len(families)
    nodes = {}
    @lru_cache(None)
    def prove(state,k):
        if k==0:
            return next(members(state))
        chosen = []
        left = ALL
        for used,yes,d in tests:
            narrowed = used & state
            if left & ~yes and narrowed and not can(narrowed,k-1):
                chosen.append((narrowed,yes,d))
                left &= yes
                if not left:
                    break
        require(left==0,"adversary misses a proposal")
        # Delete redundant branches while retaining an empty intersection.
        for item in reversed(chosen.copy()):
            if common(z for _,_,z in chosen if z!=item[2])==0:
                chosen.remove(item)
        children = tuple((CODES.index(d),prove(child,k-1)) for child,_,d in chosen)
        return nodes.setdefault(children,offset+len(nodes))

    start = prove(root,6)
    print("Lower search",can.cache_info(),"proof nodes",len(nodes))
    can.cache_clear()
    prove.cache_clear()
    return start,list(nodes)


def build():
    sets,tables = two_sites()
    print("Distinct maximal examples from two sites",len(sets))
    start,nodes = adversary(sets)
    avail = [common(ds) for ds in sets]
    static = []
    extras = []
    covered = 0
    for program,requirements in maximal():
        goal = common(requirements)
        require(not goal&covered,"overlapping fixed-list witnesses")
        covered |= goal
        if goal in avail:
            static.append(avail.index(goal))
        else:
            static.append(len(tables)+len(extras))
            extras.append(compatible_clique(program,goal))
    print("Fixed list witnesses",len(static),"clique supplements",len(extras))
    return dict(books=tables,extra=extras,menu=static,nodes=nodes,root=start)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args = p.parse_args()
    if args.record:
        require(not PROOF.exists(),"existing proofs")
    start = process_time()
    data = pack(build())
    if args.record:
        with PROOF.open("xb") as out:
            out.write(zlib.compress(data,9))
    require(zlib.decompress(PROOF.read_bytes())==data,"different proof")
    print("Proof construction process seconds",round(process_time()-start,4))
    print(PROOF,len(data),PROOF.stat().st_size,sha256(data).hexdigest())
