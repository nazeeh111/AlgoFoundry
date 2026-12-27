"""Post-study limit of choosing and reordering formulas from any optimal policy.

This oracle knows the target. Its cost is a deterministic lower bound,
never a measurement for a deployable algorithm.
"""
from functools import lru_cache
from itertools import chain
from math import comb
from .instrument_sensitivity import (BASE, RIVALS, check, distribution, dump, losses,
                                     probability, read, stamp)


def code(delta):
    """Base 256, one digit per signed group difference. At most 160 layouts."""
    check(-6<=delta<=6, "two attempts on at most three conditions")
    return 1<<(8*(delta+6))


@lru_cache(None)
def pair(word):
    values = [d for d in range(-6,7) if d
              for _ in range((word//code(d))%256)]
    d = sum(values)
    return d,probability(tuple(sorted(map(abs,values))),d)


def decision(state):
    tests = list(map(pair,state))
    return min(d for d,p in tests)>0 and max(p for d,p in tests)*20<1


def advance(initial,moves,limit):
    """Count task subsets. Retain one witness per vector of marginal histograms."""
    layers = [{initial:(1,())}]+[{} for _ in range(limit)]
    for names,debts in moves:
        for r in range(limit,0,-1):
            for how in range(1,min(len(names),r)+1):
                change = [code(v+2*how)-code(v) for v in debts]
                ways = comb(len(names),how)
                for old,(mass,witness) in layers[r-how].items():
                    state = tuple(x+y for x,y in zip(old,change,strict=True))
                    added = witness+names[:how]
                    prior,best = layers[r].get(state,(0,added))
                    layers[r][state] = (prior+mass*ways,min(best,added))
    return layers


def frontier(initial,moves):
    count = sum(len(a) for a,b in moves)
    check(len(initial)==4 and count>0,"unreachable cases needed")
    limit = min(2,count)
    while True:
        layers = advance(initial,moves,limit)
        curve = []
        for k,hist in enumerate(layers):
            size = sum(v[0] for v in hist.values())
            check(size==comb(count,k),"incomplete subset coverage")
            passing = sum(v[0] for s,v in hist.items() if decision(s))
            best = min(max(pair(h)[1] for h in s) for s in hist)
            curve.append(dict(k=k,subsets=size,passing=passing,
                              distinct_states=len(hist),minimax=str(best)))
            if passing:
                chosen,state = min((witness,s) for s,(mass,witness) in hist.items() if decision(s))
                return dict(minimum=k,curve=curve,example=list(chosen),after=report(state))
        check(limit<count,"no finite rescue suffices")
        limit = min(2*limit,count)


def report(state):
    return {name:dict(saved=pair(w)[0],p=str(pair(w)[1]))
            for name,w in zip(RIVALS,state,strict=True)}


def result(keys,answers,minima,group):
    family,_,tag = group.partition("-")
    blocks = {}
    for i,k in enumerate(keys):
        if k.startswith(family+"-") and k.endswith(tag):
            blocks.setdefault(k.rsplit("-",1)[0],[]).append(i)
    check(len(blocks)==160 and all(len(b)==(1 if tag else 3) for b in blocks.values()),
          "layout count")
    optimistic = [2*int(x==2) for x in minima]
    def delta(ids,price):
        return tuple(sum(answers[n][i]-price[i] for i in ids) for n in RIVALS)
    def stats(price):
        return tuple(sum(code(d) for d in col)
                     for col in zip(*(delta(ids,price) for ids in blocks.values()),strict=True))
    def bill(price):
        return sum(price[i] for i in chain(*blocks.values()))
    moves = [(tuple(keys[i] for i in ids if optimistic[i]),delta(ids,optimistic))
             for ids in blocks.values() if any(optimistic[i] for i in ids)]
    base = stats(optimistic)
    return dict(misses=bill(optimistic)//2,select=bill(minima),rerank=bill(optimistic),
                select_tests=report(stats(minima)),rerank_tests=report(base),
                extra=frontier(base,moves))


def summarize(rows,model,answers,bounds):
    all_cuts,mids = distribution(rows,model)
    vectors = [losses(w,len(rows)) for w in all_cuts]
    keys = [r["key"] for r in rows]
    cols = list(zip(*vectors,strict=True))
    minima = list(map(min,cols))
    changing = [i for i,col in enumerate(cols) if len(set(col))>1]
    classes = sorted([dict(varying="".join(str(v[i]) for i in changing),
                           multiplicity=all_cuts[w],midpoints=mids[w])
                      for w,v in zip(all_cuts,vectors,strict=True)],key=lambda r:r["varying"])
    names = ("ray","moment","ray-shift","moment-shift")
    groups = {g:result(keys,answers,minima,g) for g in names}
    return dict(panel=bounds["root"],order=stamp(keys),groups=groups,classes=classes,
                variable=[keys[i] for i in changing],
                common="".join(str(min(c)) if min(c)==max(c) else "-" for c in cols))


if __name__=="__main__":
    doc = summarize(*read())
    for k,v in doc["groups"].items():
        print(k,v["select"],v["rerank"],v["extra"],flush=True)
    dest = BASE/"reach.json"
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(dump(doc))
    check(dest.read_bytes()==dump(doc),"different reachability record")
