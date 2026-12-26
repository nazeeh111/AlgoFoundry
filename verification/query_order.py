"""Check all six global read optima using a special property of these data.

All comparisons are exact. Common-prefix size and first-read bounds
eliminate the delayed and alternative branches. The remaining test has
just one possible input. Verify it by working on sets of missing reads
and sorted threshold groups. Never import the order learner.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import runpy
import numpy as np

v=runpy.run_path(str(Path(__file__).with_name("dispatch.py")))
check,read,raw,Q,D=(v[name] for name in ("check","read","raw","Q","COUNT"))
ALL=frozenset(range(D))
NAMES=[*(f"stage-{j}" for j in range(1,6)),"balanced"]


def bank(root):
    profiles=read(root/"measurement-model/batch.json")
    forms=v["rules"](read(root/"screen/program.json"))
    bounds={}
    def sparse(r):
        return [(j,k) for j,k in enumerate(r[:-1]) if k]
    terms=[sparse(r) for r in forms]
    marks=[frozenset(j for j,k in row) for row in terms]
    for item in profiles:
        g=item["geometry"]
        a=F(g["real"])*(1<<g["bits"])
        b=a*F(g["spec"]["tolerance"])
        # Strict inequality on an integer left side. Store the first
        # excluded value, including the uncertainty of every term.
        cap=(a+b).__floor__()
        bounds[item["task"]]=[(-r[-1]*Q*(cap+int(r[-1]<0)-a)/b).__ceil__()
                            -v["ERROR"]*sum(map(abs,r[:-1])) for r in forms]
    out={}
    for k,p,x in read(root/"read-store/observations.json"):
        cut=bounds[k]
        hit={marks[i] for i,r in enumerate(terms) if sum(x[t]*w for t,w in r)<cut[i]}
        out[k,p]=x,hit
    return out


def solved(data):
    """Bit set of paths with at least one usable proof on each set of columns."""
    successes=Counter()
    for j,(_,hits) in enumerate(data):
        for h in hits:
            successes[h]|=1<<j
    for m in range(1,D+1):
        for t in combinations(range(D),m):
            t=frozenset(t)
            for i in t:
                successes[t]|=successes[t-{i}]
    return successes


def optimal(data,fit):
    n=len(data)
    subsets=solved(data)
    smallest=sum(min(map(len,h),default=D) for x,h in data)
    first=[sum(min((len(h|{i}) for h in hits),default=D) for _,hits in data) for i in ALL]
    pair=max(m.bit_count() for s,m in subsets.items() if len(s)==2)
    check(all(not m for s,m in subsets.items() if len(s)<2),"single observation proof")
    straight,winner=fit["reads"]
    # A common first and second measurement forces one more purchase
    # whenever this same pair lacks a proof, even with a later branch.
    delayed=3*n-pair
    possible=[i for i in range(D) if first[i]<=winner]
    check(possible==[2] and delayed>winner,"special elimination conditions do not hold")
    check(fit["queries"]==n-subsets[ALL].bit_count() and fit["samples"]==n,"count mismatch")

    @lru_cache(maxsize=None)
    def baseline(rest):
        if not rest:
            return 0,[]
        best,path=min((val,[i]+tail) for i in rest for val,tail in (baseline(rest-{i}),))
        return best+n-subsets[ALL-rest].bit_count(),path

    total,priority=baseline(ALL)
    check(total==straight and fit["static"]==dict(prefix=priority,cut=None,test=None,low=[],high=[]),
          "static optimum")
    # Compare all distinct legal threshold gaps. The two suffix costs
    # are stored in opposite value orders so that both are prefix sums.
    records=sorted(range(n),key=lambda j:data[j][0][2])
    x=np.array([data[j][0][2] for j in records],dtype=object)
    ids=np.flatnonzero(x[1:]!=x[:-1])
    gaps=x[ids]+(x[ids+1]-x[ids])//2
    check(len(ids)>0,"no threshold gap")
    pending=(1<<n)-1
    costs={frozenset():np.zeros((2,len(ids)),dtype=np.int64)}
    unknown=ALL-{2}
    for m in range(1,D):
        for t in combinations(unknown,m):
            rest=frozenset(t)
            bits=pending^subsets[ALL-rest]
            live=np.unpackbits(np.frombuffer(bits.to_bytes((n+7)//8,"little"),dtype=np.uint8),
                               bitorder="little",count=n)[records]
            left=live.cumsum()[ids]
            right=live[::-1].cumsum()[n-ids-2]
            paths=np.minimum.reduce([costs[rest-{i}] for i in rest])
            costs[rest]=paths+np.array([left,right],dtype=np.int64)

    result=costs[unknown].sum(axis=0)+n
    minimum=int(result.min())
    best=np.where(result==minimum)[0]
    pivot=int(best[0])
    def order(side):
        rest=unknown
        path=[]
        while rest:
            _,i=min((costs[rest-{j}][side,pivot],j) for j in rest)
            path.append(i)
            rest=rest-{i}
        return path
    expected=dict(prefix=[2],test=2,cut=int(gaps[pivot]),low=order(0),high=order(1))
    check(winner==minimum and fit["adaptive"]==expected and
          fit["by_test"][2]==[2,len(ids),minimum],"wrong cutoff, cost or suffix")
    return dict(n=n,clairvoyant=smallest,first=first,delayed=delayed,static=total,adaptive=minimum,
                lower=min(first),optimal_gaps=[[int(x[ids[t]]),int(x[ids[t]+1])-1] for t in best])


def play(w,x,hits):
    order=w["prefix"]
    if w["test"] is not None:
        order=order+(w["low"] if x[w["test"]]<=w["cut"] else w["high"])
    position={j:i for i,j in enumerate(order,1)}
    return min((max(position[j] for j in h) for h in hits),default=D)


def actors(fits):
    all_programs={}
    for k,r in fits.items():
        all_programs[k]=r["adaptive"]
        all_programs[k+"-static"]=r["static"]
    w=all_programs["stage-5"]
    static=all_programs["stage-5-static"]["prefix"]
    tail=[i for i in static if i not in (2,11,3)]
    all_programs.update(
        analytic=dict(prefix=[2],test=2,cut=Q,low=[11,3]+tail,high=[3,11]+tail),
        reset=dict(w,cut=Q),reversed=dict(w,low=w["high"],high=w["low"]),
        listed=dict(prefix=list(range(D)),test=None,cut=None,low=[],high=[]))
    return all_programs


def verify(root):
    source=bank(root)
    history=read(root/"unpriced-sequence.json")
    balanced=read(root/"unpriced/balanced.json")["inputs"]
    results={}
    fits={}
    data=[]
    for name,batch in zip(NAMES,[*history,balanced],strict=True):
        if name=="balanced":
            original=data
            data=[]
        data.extend(source[k,p] for k,p in batch)
        fits[name]=read(root/"read-order"/(name+".json"))
        results[name]=optimal(data,fits[name])
        print(name,results[name]["adaptive"],results[name]["optimal_gaps"],flush=True)
    check(fits["stage-5"]["adaptive"]==read(root/"read-order/program.json")==
          read(Path("model/read-order.json")),"different deployed weights")
    comparisons=read(root/"read-order/comparisons.json")
    for label,rows in (("original",original),("balanced",data)):
        for name,w in actors(fits).items():
            hist=Counter(play(w,x,h) for x,h in rows)
            check(comparisons[label][name]==dict(counts=[list(v) for v in sorted(hist.items())],
                  total=sum(k*v for k,v in hist.items())),"cross-evaluation")
    return dict(verified=results,programs=len(fits)*2,deployments=2*len(actors(fits)))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=verify(args.root)
    with args.out.open("xb") as f:
        f.write(raw(result))
