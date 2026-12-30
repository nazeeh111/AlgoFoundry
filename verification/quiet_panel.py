"""Audit the program-selection trial independently of all controllers and the generator."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.quiet_prior import ACTIONS, unpack, positive, lessons
from verification.quiet_worlds import collision
from verification.routed_quiet import check, read, pack

NAMES = ("initial","after2","after3","after4","frequency","last","scrambled","local",
         "alternating","random","blind","minimax","minimax_vote","memory","informed")
FAMILIES = ("drop","exchange","triangle","bucket")
ROOT = Path("results/quiet")
ALL = (1<<len(ACTIONS))-1
CHANGE = tuple(product((-1,0,1),repeat=6))


def marks(group):
    return tuple(int(any(x.bit_count()==i and x%2==m for x in group))
                 for i in (1,2,3) for m in (1,0))


def witnesses(book):
    """Construct a legal array for every required preference.

    Put unused events on separate sites with private symbols. Sites not
    receiving an event are quiet. All symbols have explicit cause lists.
    """
    n = book["key"][1]
    alphabet = {i:[i] for i in range(1,1<<n)}
    alphabet.update({-j:v for j,v in enumerate(book["groups"],1)})
    incidence = defaultdict(list)
    for label,group in alphabet.items():
        vector = marks(group)
        for mask in group:
            if mask.bit_count()<=3:
                incidence[mask].append((label,vector))
    found = {}
    for left in range(1,1<<n,2):
        for right in range(2,1<<n,2):
            used = left|right
            if left&right or used.bit_count()>4:
                continue
            for (x,a),(y,b) in product(incidence[left],incidence[right]):
                d = tuple(u-v for u,v in zip(a,b,strict=True))
                if d not in found:
                    check(x!=y,"ambiguous sites")
                    tail = [1<<j for j in range(n) if not used>>j & 1]
                    row = [y,x,*tail]+[0]*(n-len(tail)-2)
                    found[d] = row
    return alphabet,found


@lru_cache(None)
def passing(d):
    """Pack in 64-program chunks to avoid changing a long integer per bit."""
    pieces = []
    for begin in range(0,len(ACTIONS),64):
        mask = sum(1<<i for i,v in enumerate(ACTIONS[begin:begin+64]) if positive(v,d))
        pieces.append(mask.to_bytes(8,"little"))
    return int.from_bytes(b"".join(pieces),"little")


def satisfying(directions):
    available = ALL
    for d in directions:
        available &= passing(d)
    return available


@lru_cache(maxsize=256)
def strongest(remaining):
    """Binary search the smallest achievable cap on one remaining response."""
    candidates = [(m.bit_count(),m) for m in (remaining & passing(d) for d in CHANGE)]
    def allowed(bound):
        meet = remaining
        for count,mask in candidates:
            if count>bound:
                meet &= mask
                if not meet:
                    break
        return meet
    low,high = -1,remaining.bit_count()
    while high-low>1:
        mid = (high+low)//2
        if allowed(mid):
            high = mid
        else:
            low = mid
    return allowed(high)


def orders():
    archive = unpack("model/quiet-rank.zlib")
    first,second,third = [archive[str(k)] for k in (2,3,4)]
    idx = dict(zip(ACTIONS,range(len(ACTIONS)),strict=True))
    random = list(range(len(ACTIONS)))
    Random(192831).shuffle(random)
    def close(v):
        return [-sum(abs(a-b) for a,b in zip(v,w,strict=True)) for w in ACTIONS]
    scores = dict(initial=[0]*len(ACTIONS),after2=first,after3=second,after4=third,
                  frequency=archive["frequency"],random=random,
                  last=[b-a for a,b in zip(second,third,strict=True)],
                  scrambled=[third[idx[(*w[1:],w[0])]] for w in ACTIONS],
                  local=close((2,-1,1,0,0,0)),alternating=close((1,-1,1,-1,1,-1)))
    ranks = {}
    for tag,row in scores.items():
        ids = sorted(range(len(row)),key=lambda i:-row[i])
        groups = [ids[k:k+128] for k in range(0,len(ids),128)]
        ranks[tag] = [(sum(1<<j for j in g),g) for g in groups]
    return ranks


def priority(name,live,errors,ranks,archive):
    if name=="memory":
        possible = []
        for ds,marks0 in archive:
            options = live & marks0
            if options and any(d in ds for d in errors):
                possible.append((-sum(d in ds for d in errors),marks0.bit_count(),options & -options))
        if possible:
            return min(possible)[-1].bit_length()-1
        name = "frequency"
    if name=="blind":
        name = "after4"
    if name in ("minimax","minimax_vote","informed"):
        live = strongest(live)
        name = "frequency" if name=="minimax_vote" else "initial"
    for mask,items in ranks[name]:
        if mask&live:
            return next(i for i in items if live>>i & 1)
    raise ArithmeticError("no such program")


def trace(name,action,hidden,ranks,archive):
    status,tries = action
    check(1<=len(tries)<=8,"attempt budget")
    live = ALL
    if name=="informed":
        private = witnesses(dict(key=("base",4,0),groups=[]))[1]
        live = satisfying(private)
        check(len(private)==6 and live.bit_count()==644,"incorrect prior information")
    errors = set()
    for turn,(j,reply) in enumerate(tries,1):
        check(type(j) is int and j==priority(name,live,errors,ranks,archive),"wrong proposal")
        miss = next((v for v in hidden if not positive(ACTIONS[j],CHANGE[v])),None)
        check(reply==miss,"incorrect verifier")
        if miss is None:
            check(status=="solved" and turn==len(tries),"bad stop on solution")
            return turn
        if name=="blind":
            live &= ~(1<<j)
        else:
            errors.add(CHANGE[miss])
            live &= passing(CHANGE[miss])
        if not live:
            check(status=="refuted" and turn==len(tries),"bad stop on refutation")
            return 9
    check(len(tries)==8 and status=="limit","premature stop")
    return 9


def static_sizes():
    heads = unpack("model/quiet-rank.zlib")
    buckets = dict(initial=1,random=len(ACTIONS),minimax=1,informed=1)
    for name in ("after2","after3","after4"):
        buckets[name] = len(set(heads[name[-1]]))
    buckets["minimax_vote"] = buckets["frequency"] = buckets["memory"] = len(set(heads["frequency"]))
    buckets["blind"] = buckets["scrambled"] = buckets["after4"]
    buckets["last"] = len({x-y for x,y in zip(heads["4"],heads["3"],strict=True)})
    for name,target in (("local",(2,-1,1,0,0,0)),("alternating",(1,-1,1,-1,1,-1))):
        buckets[name] = len({sum(abs(x-y) for x,y in zip(target,w,strict=True)) for w in ACTIONS})
    step = len(ACTIONS)//8
    sizes = {name:step*count for name,count in buckets.items()}
    for rows in {ds for block in lessons(read()[1]) for _,ds in block}:
        if satisfying(rows):
            sizes["memory"] += step+2*(1+len(rows))
    return dict(actions=6*len(ACTIONS),ternary_masks=len(CHANGE)*step,
                survivor_mask=step,policy_tables=sizes)


def audit(data,key,seed,ranks,archive):
    book = data["book"]
    check(tuple(book["key"])==key,"wrong instrument")
    h = book["silent"]
    check(not collision(dict(enumerate(book["groups"])),[h] if h else []),"ambiguous instrument")
    names,pairs = witnesses(book)
    ds = sorted(pairs)
    order = Random(int(sha256(pack(["quiet-panel-1",seed,key,"replies"])).hexdigest(),16))
    shuffled = ds.copy()
    order.shuffle(shuffled)
    ids = list(map(CHANGE.index,shuffled))
    check(ids==data["feedback"],"wrong direction set or order")
    check(satisfying(ds).bit_count()==data["solutions"],"wrong library ceiling")
    check(len(data["ns"])==len(NAMES) and all(type(t) is int and t>=0 for t in data["ns"]),
          "bad process times")
    costs = [trace(m,out,ids,ranks,archive) for m,out in zip(NAMES,data["runs"],strict=True)]
    return tuple(ds),costs


def verify():
    history = read()[1]
    train = {ds for block in lessons(history) for _,ds in block}
    exposures = json.loads((ROOT/"exposed.json").read_bytes())
    known = {tuple(CHANGE[i] for i in key) for layer in exposures.values() for key in layer}
    check(train<=known,"missing training exposures")
    old = set().union(*known)
    memory = [(frozenset(ds),satisfying(ds)) for ds in train]
    ranks = orders()
    seed = json.loads((ROOT/"registration.json").read_bytes())["plan"]
    first,*lines = (ROOT/"attempt.jsonl").read_bytes().splitlines()
    header = json.loads(first)
    check(header["bytes"]==static_sizes(),"logical storage")
    check(header["seed"]==seed and tuple(header["policies"])==NAMES and
          header["limit"]==8 and header["subjects"]==128,"header")
    subjects = list(product(FAMILIES,range(5,9),range(8)))
    seen = set()
    disagreements = [0]*len(NAMES)
    index = defaultdict(list)
    stats = json.loads((ROOT/"summary.json").read_bytes())
    for raw,key in zip(lines,subjects,strict=True):
        data = json.loads(raw)
        ds,costs = audit(data,key,seed,ranks,memory)
        rows = [(c,len(x),tag=="refuted") for c,(tag,x) in zip(costs,data["runs"],strict=True)]
        index["all"].append(rows)
        if data["solutions"]:
            index["all_feasible"].append(rows)
        if ds not in seen and ds not in known:
            if data["solutions"]:
                proposals = [tuple(j for j,_ in path) for _,path in data["runs"]]
                for i,programs in enumerate(proposals):
                    disagreements[i] += programs!=proposals[3]
                index["primary"].append(rows)
                index[key[0]].append(rows)
                if any(v not in old for v in ds):
                    index["new_direction"].append(rows)
            else:
                index["refutation"].append(rows)
        seen.add(ds)
    check(len(seen)==stats["unique"] and len(train&seen)==stats["overlap"] and
          len(seen&known)==stats["exposed"],"distinct tasks")
    for j,method in enumerate(NAMES):
        delta = [x[j][0]-x[3][0] for x in index["primary"]]
        check(stats["divergence"][method]==[disagreements[j],sum(x>0 for x in delta),
              sum(x<0 for x in delta)],"paired comparison")
    for cohort in (*FAMILIES,"primary","new_direction","refutation","all_feasible","all"):
        part = index[cohort]
        report = stats["metrics"][cohort]
        check(report["n"]==len(part) and set(report["methods"])==set(NAMES),"sample size")
        for i,method in enumerate(NAMES):
            costs = [row[i][0] for row in part]
            values = [costs.count(1),len(costs)-costs.count(9),sum(costs),
                      sum(row[i][1] for row in part),sum(row[i][2] for row in part)]
            check(values==report["methods"][method],"incorrect score")
    means = [sum(x[j][0] for x in index["primary"]) for j in range(len(NAMES))]
    advances = all(means[i]<means[i-1] for i in range(1,4))
    wins = means.index(min(means))==3 and means.count(means[3])==1
    check(stats["progressive"]==advances and stats["best"]==wins and
          stats["passed"]==bool(wins and advances and all(index[f] for f in FAMILIES)),"decision")
    print("Independent reconstruction",len(subjects),"instruments",len(subjects)*len(NAMES),"paths")
    print("Primary",len(index["primary"]),means,"pass",stats["passed"])


if __name__=="__main__":
    verify()
