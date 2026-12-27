"""Independent per-task coverage and exact counts of hypothetical corrections.

The reader intersects a single task's allowed beam cells with the
source regions directly. It groups *layouts* with identical capacities
and four debts, enumerates the occupancy partitions in each type, then
counts choices of distinct tasks. No ranking or decoding code is used.
"""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement
from math import comb, factorial, prod
from pathlib import Path
import runpy

S = runpy.run_path(str(Path(__file__).with_name("instrument_sensitivity.py")))
W,require,raw = S["W"],S["require"],S["raw"]
NAMES = ("centroid","fixed","beam-09","beam-14")


def attainable(row,model):
    """Allowed actions for this one task, disregarding cross-task compatibility."""
    options = list(model["fixed"])
    for gate in model["boxes"]:
        x = row["features"][gate["feature"]]
        lo,hi = gate["cut"]
        if x<=hi:
            options.extend(gate["low"])
        if x>lo:
            options.extend(gate["high"])
    values = set()
    for g,lo,hi in options:
        coverage = 0
        for a,b,loss in row["loss"][g]:
            width = min(b,hi)-max(a,lo)+1
            if width>0:
                values.add(loss)
                coverage += width
        require(coverage==hi-lo+1,"unpriced action")
    require(values and values<={0,1,2}, "missing or illegal loss")
    return values


@lru_cache(None)
def rate(ds):
    return S["threshold"](ds)


def columns(blocks):
    return tuple(tuple(sorted(z for z in col if z)) for col in zip(*blocks,strict=True))


def bill(x):
    return {name:dict(saved=sum(col),p=str(rate(col))) for col,name in zip(x,NAMES,strict=True)}


def histograms(k,types):
    """Enumerate unordered occupancy partitions, restoring all labelled subsets."""
    if not types:
        yield (),1
        return
    ((cap,ds),m), *tail = types
    # There are m layouts of this type and cap candidate cases in each.
    for take in combinations_with_replacement(range(min(cap,k)+1),m):
        n = sum(take)
        if n>k:
            continue
        mult = factorial(m)//prod(factorial(t) for t in Counter(take).values())
        mult *= prod(comb(cap,t) for t in take)
        updates = tuple(tuple(v+2*t for v in ds) for t in take)
        for other,ways in histograms(k-n,tail):
            yield updates+other,mult*ways


def audit_group(group,keys,available,agents,table):
    family,_,tag = group.partition("-")
    names = [q for q in keys if q.startswith(family+"-") and q.endswith(tag)]
    missing = {q for q in names if available[q]=={2}}
    best = {q:min(available[q]) for q in names}
    cost = {q:2*int(q in missing) for q in names}
    ids = {q:i for i,q in enumerate(keys)}
    def block_loss(positions,policy):
        return tuple(sum(agents[a][ids[q]]-policy[q] for q in positions) for a in NAMES)
    blocks = {}
    for name in names:
        blocks.setdefault(name.rsplit("-",1)[0],[]).append(name)
    def replay(policy):
        return bill(columns([block_loss(block,policy) for block in blocks.values()]))
    require(len(blocks)==160 and len(missing)==table["misses"],"incorrect unattainability")
    require(sum(best.values())==table["select"] and replay(best)==table["select_tests"] and
            sum(cost.values())==table["rerank"] and replay(cost)==table["rerank_tests"],"bound")
    constant,types = [],Counter()
    for block in blocks.values():
        d = block_loss(block,cost)
        cap = len(set(block)&missing)
        if cap:
            types[cap,d]+=1
        else:
            constant.append(d)
    bounds = table["extra"]
    k = bounds["minimum"]
    require(type(k) is int and 0<k<=len(missing) and len(bounds["curve"])==k+1,"distance")
    # Each correction reduces this subject's loss by exactly two.
    start = sum(v[0]*n for (_,v),n in types.items())
    records = [Counter() for _ in range(k+1)]
    for config,weight in histograms(k,list(types.items())):
        t,r = divmod(sum(a[0] for a in config)-start,2)
        require(r==0 and 0<=t<=k,"subset index")
        records[t][columns(constant+list(config))]+=weight
    for i,states in enumerate(records):
        smallest,ok = Fraction(1),0
        for cols,multiplicity in states.items():
            p = max(rate(col) for col in cols)
            smallest = min(p,smallest)
            if p*20<1 and min(map(sum,cols))>0:
                ok += multiplicity
        size = sum(states.values())
        require(size==comb(len(missing),i) and ((i==k)==bool(ok)),"subset count or first success")
        require(raw(bounds["curve"][i])==raw(dict(k=i,subsets=size,passing=ok,
                distinct_states=len(states),minimax=str(smallest))),"wrong count or tail")
    example = set(bounds["example"])
    require(len(example)==len(bounds["example"])==k and example<=missing,"unknown correction")
    for case in example:
        cost[case] = 0
    after = replay(cost)
    require(after==bounds["after"] and all(v["saved"]>0 and Fraction(v["p"])*20<1
            for v in after.values()), "unattained decision")
    print(group,"minimum",k,"passing subsets",ok,"of",size,"best maximum",smallest)


def verify():
    rows,models,agents,_,cert,_ = W["records"]()
    src = W["source"](W["TARGET"],"reach")
    keys = [q["key"] for q in rows]
    require(src["panel"]==cert["root"] and src["order"]==W["token"](keys), "case order")
    m = models["models"][-1]
    availability = {r["key"]:attainable(r,m) for r in rows}
    variable = [k for k in keys if len(availability[k])>1]
    common = "".join("-" if k in variable else str(min(availability[k])) for k in keys)
    require(variable==src["variable"] and common==src["common"], "invariant cases")
    idx = [keys.index(q) for q in variable]
    all_cuts,midpoints = S["split_masses"](rows,m)
    records = []
    for word,n in all_cuts.items():
        require(all(y in availability[k] for k,y in zip(keys,word,strict=True)), "unattained")
        records.append(dict(multiplicity=n,midpoints=midpoints[word],
                            varying="".join(str(word[i]) for i in idx)))
    require(raw(sorted(records,key=lambda q:q["varying"]))==raw(src["classes"]) and
            all({w[i] for w in all_cuts}==availability[k] for i,k in enumerate(keys)),
            "incorrect response table")
    print("invariant",Counter(common))
    for g in ("ray","moment","ray-shift","moment-shift"):
        audit_group(g,keys,availability,agents,src["groups"][g])


if __name__=="__main__":
    verify()
