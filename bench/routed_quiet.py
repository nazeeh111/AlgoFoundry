"""Learn a local stop rule from small signed additions.

The fitting loop sees ordered winner and rival signatures and how many
events they use. It tests symmetries of that data, pools subsets in each
orbit by OR, proposes a largest pair size, and searches for a sparse
perceptron that orders every observed comparison through that size.
"""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from time import process_time
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from bench.routed_train import pack

MODEL = Path("model/routed-quiet.json")
LOG = Path("results/routed/quiet-fit.zlib")
COURSE = ((2,3),(3,4),(4,6))
LIMIT = 256


def trial(magnitudes):
    """Construct all legal pairs on two distinct nonquiet channels."""
    emission = [{0}]
    for t in magnitudes:
        emission += [{value+sign*t for value in options for sign in (-1,1)}
                     for options in emission]
    # A marked sum can vanish exactly in the ambiguous signed cases.
    for i in range(1,len(emission),2):
        if 0 in emission[i]:
            return i, set()
    signatures = {}
    for i,values in enumerate(emission):
        for v in values:
            if v > 0:  # reflection preserves every membership
                signatures[v] = signatures.get(v,0) | (1<<i)
    active = [{signatures[v] for v in values if v>0} for values in emission]
    records = set()
    for a in range(1,len(emission),2):
        for b in range(2,len(emission),2):
            if a&b:
                continue
            excess = (a|b).bit_count()-2
            records.update((excess,x,y) for x in active[a] for y in active[b])
    return 0,records


def symmetries(n, evidence):
    """Retain a transposition only if it preserves all labeled examples."""
    swaps, rejected = [], []
    for i,j in combinations(range(n),2):
        def swap(s):
            return s^(1<<i)^(1<<j) if ((s>>i)^(s>>j))&1 else s
        names = [swap(s) for s in range(1<<n)]
        @lru_cache(None)
        def act(x):
            return sum(1<<t for s,t in enumerate(names) if x>>s & 1)
        bad = next(((k,x,y) for k,x,y in sorted(evidence)
                    if (k,act(x),act(y)) not in evidence),None)
        act.cache_clear()
        if bad is None:
            swaps.append((i,j,names))
        else:
            rejected.append([i,j,bad])
    # Order by size and then by the least bit mask in an orbit.
    unseen = set(range(1,1<<n))
    groups = []
    while unseen:
        seed = min(unseen,key=lambda i:(i.bit_count(),i))
        orbit = {seed}
        frontier = [seed]
        for s in frontier:
            for _,_,rename in swaps:
                t = rename[s]
                if t not in orbit:
                    orbit.add(t)
                    frontier.append(t)
        groups.append(sorted(orbit))
        unseen -= orbit
    return dict(kept=[[i,j] for i,j,_ in swaps],rejected=rejected,groups=groups)


def project(evidence, groups):
    masks = [sum(1<<s for s in g) for g in groups]
    return {(b,tuple(int(bool(x&u))-int(bool(y&u)) for u in masks)) for b,x,y in evidence}


def extend(previous, n):
    require(len(previous)<=n,"representation shortened")
    return previous+(0,)*(n-len(previous))


def learn(examples, initial):
    """Try the broadest observed range first. Prove pair conflicts where possible."""
    width = len(initial)
    attempts = []
    def opposite(pool):
        return next((v for v in sorted(pool) if tuple(-x for x in v) in pool),None)

    for budget in sorted({b for b,_ in examples},reverse=True):
        constraints = {d for b,d in examples if b<=budget}
        full = tuple(range(width))
        conflict = opposite(constraints)
        if conflict is not None:
            attempts.append([budget,full,"opposite",conflict])
            continue
        for cols in (c for k in range(width+1) for c in combinations(full,k)):
            pool = {tuple(d[i] for i in cols) for d in constraints}
            conflict = opposite(pool)
            if conflict is not None:
                attempts.append([budget,cols,"opposite",conflict])
                continue
            w = tuple(initial[i] for i in cols)
            updates = []
            for step in range(LIMIT+1):
                gap,v = min((sum(a*b for a,b in zip(w,d,strict=True)),d) for d in pool)
                if gap > 0:
                    attempts.append([budget,cols,"fit",updates])
                    chosen = tuple(w[cols.index(i)] if i in cols else 0 for i in full)
                    return dict(budget=budget,weights=chosen,attempts=attempts)
                if step==LIMIT:
                    break
                w = tuple(a+b for a,b in zip(w,v,strict=True))
                updates.append(v)
            attempts.append([budget,cols,"limit",updates])
    raise ArithmeticError("no accepted rule")


def fit():
    previous, accumulated, stages = (),set(),[]
    for n,bound in COURSE:
        evidence, raw = set(),[]
        for values in product(range(1,bound+1),repeat=n):
            collision, pairs = trial(values)
            raw.append((collision,pairs))
            evidence.update(pairs)
        keys = sorted(evidence)
        address = {v:j for j,v in enumerate(keys)}
        tasks = [c if c else sorted(address[p] for p in rows) for c,rows in raw]
        sym = symmetries(n,evidence)
        groups = sym["groups"]
        # Only carry a coordinate across stages when the older source
        # subsets lying in its orbit are exactly the old orbit.
        if stages:
            old = stages[-1]["symmetry"]["groups"]
            restricted = [[s for s in g if s < (1<<(n-1))] for g in groups]
            require(restricted[:len(old)]==old and not any(restricted[len(old):]),
                    "incompatible learned symmetries")
        recent = project(evidence,groups)
        count = len(groups)
        accumulated = {(b,extend(v,count)) for b,v in accumulated} | recent
        before = extend(previous,count)
        zeros = (0,)*count
        history = {}
        for variant,start,cases in (("warm",before,accumulated), ("cold",zeros,accumulated),
                                    ("recent",zeros,recent), ("reversed",before[::-1],accumulated)):
            history[variant] = learn(cases,start)
        previous = history["warm"]["weights"]
        stages.append(dict(events=n,bound=bound,evidence=keys,tasks=tasks,symmetry=sym,
                           directions=sorted(accumulated),runs=history))
    checkpoint = stages[-1]["runs"]["warm"]
    groups = stages[-1]["symmetry"]["groups"]
    # Convert learned orbits to predicates with a meaning for a new event count.
    tags = []
    for group in groups:
        size,marked = group[0].bit_count(),group[0]&1
        require(group==[m for m in range(1,1<<n) if m.bit_count()==size and m&1==marked],
                "orbit lacks a size and incidence interpretation")
        tags.append((size,marked))
    terms = [(*t,c) for t,c in zip(tags,previous,strict=True) if c]
    return dict(terms=terms,budget=checkpoint["budget"]), dict(stages=stages,limit=LIMIT)


def describe(model,history):
    print("Selected",model)
    for stage in history["stages"]:
        kept = sum(isinstance(r,list) for r in stage["tasks"])
        print(stage["events"],"events",kept,"of",len(stage["tasks"]),"solvable",
              len(stage["evidence"]),"raw rows",len(stage["directions"]),"pooled rows")
        print("swaps",stage["symmetry"]["kept"])
        for name,run in stage["runs"].items():
            costs = Counter(v[2] for v in run["attempts"])
            updates = sum(len(v[3]) for v in run["attempts"] if v[2]!="opposite")
            print(name,run["budget"],run["weights"],dict(costs),updates)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not MODEL.exists() and not LOG.exists(), "existing training")
    start = process_time()
    model,history = fit()
    print("Fit process seconds",round(process_time()-start,5))
    describe(model,history)
    if args.record:
        with MODEL.open("xb") as out:
            out.write(pack(model))
        with LOG.open("xb") as out:
            out.write(zlib.compress(pack(history),9))
    require(pack(model)==MODEL.read_bytes(),"model drift")
    require(pack(history)==zlib.decompress(LOG.read_bytes()),"trace drift")
    print("Model",MODEL.stat().st_size,sha256(pack(model)).hexdigest())
    print("History",LOG.stat().st_size,"bytes compressed, raw",len(pack(history)),sha256(pack(history)).hexdigest())
