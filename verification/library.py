"""Independent proof-library audit from measured curves.

Rebuild the nonnegative cone, solve every two-coordinate projection
with exact rational intervals, then replay the source fits using
bit sets. No implementation of the compiler or learner is imported.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import combinations,product
from math import lcm
from pathlib import Path
import runpy
import numpy as np

HERE=Path(__file__).parent
prior=runpy.run_path(str(HERE/"read_transfer.py"))
order,read,raw,check,Q,D,BASE=(prior[k] for k in ("order","read","raw","check","Q","D","FORMS"))
SITES=tuple(prior["v"]["S"])
INDEX=tuple(range(D))
ALL=(1<<D)-1
ARMS=("original","single","pairs","both")


def forms():
    """Normalize the target coefficient to +/-1. For each signed
    hinge equality, intersect all remaining half-lines and keep
    endpoints. Also check each coefficient axis for a box kink."""
    knots=sorted({100}|{i for pair in SITES for i in pair})
    def values(f):
        return tuple(f(a)+f(b)-(2*f(0) if 4<=k<10 else 0)
            for k,(a,b) in enumerate(SITES))+(2*f(100),)
    poles={values(lambda t:1)}
    for k,sign in product(knots,(-1,1)):
        poles.add(values(lambda t:max(0,(t-k)*sign)))
    records=set()
    for i,j in combinations(INDEX,2):
        rows={(v[i],v[j],v[D]) for v in poles}
        for a,b,t in rows|{(1,0,0),(0,1,0)}:
            if not (a or b):
                continue
            for sign in (-1,1):
                u,v=(-F(sign*t,a),0) if a else (0,-F(sign*t,b))
                lo=hi=None
                for p,q,r in rows:
                    slope=p*b-q*a
                    base=u*p+v*q+sign*r
                    if not slope:
                        if base<0:
                            break
                        continue
                    limit=-F(base,slope)
                    if slope>0 and (lo is None or lo<limit):
                        lo=limit
                    if slope<0 and (hi is None or hi>limit):
                        hi=limit
                    if lo is not None and hi is not None and hi<lo:
                        break
                else:
                    for z in {lo,hi}-{None}:
                        coeff=[0]*(D+1)
                        coeff[i],coeff[j],coeff[D]=u+b*z,v-a*z,sign
                        scale=lcm(*(x.denominator for x in coeff))
                        records.add(tuple(int(h*scale) for h in coeff))
    check(len(records)==64 and sum(not any(r[:-1]) for r in records)==1,"wrong cone size")
    new={r for r in records if any(r[:-1])}
    check(len(set(BASE))==108,"earlier rules")
    union=set(BASE)|new
    def key(r):
        return sum(bool(n) for n in r[:-1]),sum(1<<i for i,w in enumerate(r[:-1]) if w),r
    return sorted(union,key=key)


class Library:
    def __init__(self,table):
        self.rows=forms()
        check([list(v) for v in self.rows]==table,"different robust proof catalogue")
        self.support=[sum(1<<j for j,n in enumerate(row[:-1]) if n) for row in self.rows]
        self.fixed=frozenset(j for j,v in enumerate(self.rows) if v in BASE)
        self.full=frozenset(range(len(table)))
        self.extra=self.full-self.fixed
        self.one={j for j in self.extra if self.support[j].bit_count()==1}
        check(len(self.extra)==53 and len(self.one)==1,"unexpected new proofs")
        self.variants=dict(original=self.fixed,single=self.fixed|self.one,
                           pairs=self.full-self.one,both=self.full)
        self.terms=[[(j,n) for j,n in enumerate(v[:-1]) if n] for v in self.rows]
        self.guard=[10*sum(abs(w) for _,w in p) for p in self.terms]

    def bounds(self,g):
        mu=F(g["real"])*(1<<g["bits"])
        slack=mu*F(g["spec"]["tolerance"])
        k=(mu+slack).__floor__()
        return [t+(r[-1]*(k+int(r[-1]<0)-mu)*Q/slack).__floor__()
                for t,r in zip(self.guard,self.rows,strict=True)]

    def observe(self,x,thresholds):
        return frozenset(i for i,(t,b) in enumerate(zip(self.terms,thresholds,strict=True))
                         if sum(x[j]*u for j,u in t)+b<0)

    def samples(self):
        prices={d["task"]:self.bounds(d["geometry"]) for d in read(Path("results/measurement-model/batch.json"))}
        bank={(k,p):(x,self.observe(x,prices[k])) for k,p,x in read(Path("results/read-store/observations.json"))}
        return {"history":[bank[tuple(j)] for batch in read(Path("results/unpriced-sequence.json")) for j in batch],
                "balanced":[bank[tuple(j)] for j in read(Path("results/unpriced/balanced.json"))["inputs"]]}

    def subset(self,rows,which):
        return [(x,{self.support[j] for j in hit&which}) for x,hit in rows]


def stage(rows):
    """All resolved examples indexed by the set already bought."""
    table=[0]*(ALL+1)
    for i,(x,hits) in enumerate(rows):
        for m in hits:
            table[m]|=1<<i
    for t in range(D):
        step=1<<t
        for i in range(0,ALL+1,step*2):
            for k in range(i,i+step):
                table[k+step]|=table[k]
    return table


def static(solved,n):
    """Minimum-cost completions using suffixes only."""
    values=[None]*len(solved)
    values[ALL]=(0,[])
    for mask in range(ALL-1,-1,-1):
        best,p=min((cost,[i,*tail]) for i in INDEX if not mask>>i&1
                   for cost,tail in [values[mask|1<<i]])
        values[mask]=best+n-solved[mask].bit_count(),p
    return values[0]


def first_bounds(solved,n):
    """Lower bound when the first two measurements are specified
    and a clairvoyant can choose the remainder separately per path."""
    def finish(mask):
        rest=[1<<i for i in INDEX if not mask>>i&1]
        loss=0
        hit=0
        for count in range(len(rest)):
            for c in combinations(rest,count):
                hit|=solved[mask|sum(c)]
            loss+=n-hit.bit_count()
        return loss
    first=[n+finish(1<<i) for i in INDEX]
    delayed=min(n+n-solved[1<<i].bit_count()+finish(1<<i|1<<j) for i in INDEX for j in INDEX if j!=i)
    return first,delayed


def branch(rows,solved,i,limit):
    """Independently optimize fixed suffixes on both sides of each gap."""
    n=len(rows)
    values=sorted((x[i],j) for j,(x,_) in enumerate(rows))
    order=np.array([j for _,j in values])
    where=np.array([j for j in range(n-1) if values[j][0]!=values[j+1][0]],dtype=int)
    if len(where)==0:
        return None
    start=1<<i
    scope=[m for m in range(ALL-1,start-1,-1) if m&start]
    opt={ALL:np.zeros((2,len(where)),dtype=np.int32)}
    for m in scope:
        unknown=((1<<n)-1)^solved[m]
        unseen=np.unpackbits(np.frombuffer(unknown.to_bytes((n+7)//8,'little'),np.uint8),
            bitorder="little",count=n)[order]
        counts=unseen.cumsum(dtype=np.int32)[where]
        next_cost=np.minimum.reduce([opt[m|1<<j] for j in INDEX if not m>>j&1])
        next_cost[0]+=counts
        next_cost[1]+=unknown.bit_count()-counts
        opt[m]=next_cost
    total=n+opt[start][0]+opt[start][1]
    cost=int(total.min())
    best=np.flatnonzero(total==cost)
    loc=int(best[0])
    def suffix(side):
        path=[]
        m=start
        while m!=ALL:
            _,j=min((opt[m|1<<k][side,loc],k) for k in INDEX if not m>>k&1)
            path.append(j)
            m|=1<<j
        return path
    def gap(l):
        k=int(where[l])
        return [values[k][0],values[k+1][0]-1]
    a,b=gap(loc)
    chosen=dict(prefix=[i],cut=(a+b+1)//2,test=i,low=suffix(0),high=suffix(1))
    # At most 'limit' reads. Require a proposed branch-specific second
    # choice, then optimize *all* later priorities, including old ties.
    available=[]
    for side in (0,1):
        candidates=[]
        cost_first=opt[start][side]-np.minimum.reduce([opt[start|1<<k][side] for k in INDEX if k!=i])
        for k in INDEX:
            if k!=i:
                score=n+cost_first+opt[start|1<<k][side]+opt[start][1-side]
                if int(score.min())<=limit:
                    candidates.append(k)
        available.append(candidates)
    return dict(value=cost,program=chosen,gaps=[gap(z) for z in best],second=available,
                levels=len(where))


def bill(w,x,hits):
    order=w["prefix"]
    if w["test"] is not None:
        order=order+(w["low"] if x[w["test"]]<=w["cut"] else w["high"])
    check(sorted(order)==list(INDEX),"invalid order")
    seen=0
    for j,i in enumerate(order,1):
        seen|=1<<i
        if any(s&seen==s for s in hits):
            return j
    return D


def cost(w,rows):
    return sum(bill(w,x,h) for x,h in rows)


def minimum(rows,summary,limit=None):
    solved=stage(rows)
    n=len(rows)
    fixed,sequence=static(solved,n)
    check(summary["static"]==dict(prefix=sequence,cut=None,test=None,low=[],high=[])
          and summary["samples"]==n and summary["queries"]==n-solved[ALL].bit_count(),"fixed ranking")
    lower,delayed=first_bounds(solved,n)
    goal=summary["reads"][1]
    bound=max(goal,limit or 0)
    check(min(fixed,delayed)>bound,"delayed test needs further search")
    options={}
    for j,v in enumerate(lower):
        if v<=bound:
            result=branch(rows,solved,j,bound)
            if result:
                options[j]=result
    winner,k=min((item["value"],j) for j,item in options.items())
    check([fixed,winner]==summary["reads"] and options[k]["program"]==summary["adaptive"],
          "adaptive ranking")
    check(cost(summary["adaptive"],rows)==winner,"winner charge")
    roots=[i for i,item in options.items() if item["value"]==winner]
    return dict(loss=winner,fixed=fixed,first=lower,delayed=delayed,roots=roots,
                optimal_gaps=options[k]["gaps"],costs={str(i):v["value"] for i,v in options.items()},
                seconds={str(i):v["second"] for i,v in options.items()},limit=bound)


def check_maps(data,lib):
    logs=lib.samples()
    results={}
    for label,table in data["samples"].items():
        rows=logs[label]
        check(table["rules"]==len(lib.full) and table["base"]==sorted(lib.fixed),"library")
        solves=table["solves"]
        verified=[]
        keys=[]
        for j,item in enumerate(solves):
            permit=lib.full-set(item["disabled"])
            check(permit not in keys and lib.fixed<=permit,"invalid solve")
            keys.append(permit)
            bound=4635 if j==0 and label=="history" else None
            entry=minimum(lib.subset(rows,permit),item["fit"],bound)
            verified.append(entry)
            print(label,j,entry["loss"],entry["roots"],entry["seconds"],flush=True)
        leaves=[]
        def cover(node,required,possible):
            j=node["fit"]
            check(keys[j]==possible,"incorrect maximum")
            choice=solves[j]["fit"]["adaptive"]
            low=cost(choice,lib.subset(rows,required))
            if "test" in node:
                i=node["test"]
                check(i in possible-required and low-verified[j]["loss"]==node["gap"]>0,"invalid split")
                before=cover(node["absent"],required,possible-{i})
                after=cover(node["present"],required|{i},possible)
                return before+after
            check(low==verified[j]["loss"]==node["loss"],"open interval")
            size=2**len(possible-required)
            check(size==node["coverage"],"invalid coverage")
            leaves.append(dict(fit=j,required=sorted(required-lib.fixed),
                               disabled=sorted(lib.full-possible),size=size))
            return size
        n=cover(table["root"],lib.fixed,lib.full)
        check(n==2**len(lib.extra),"incomplete coverage")
        results[label]=dict(certificates=verified,leaves=leaves,libraries=n)
    check(set(results)=={"history","balanced"},"source logs")
    return results


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/program-map.json"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=read(args.root)
    lib=Library(report["rules"])
    result=check_maps(report,lib)
    with args.out.open("xb") as stream:
        stream.write(raw(result))
