"""Exact graph-module optimization under a specified width and size ceiling.

All arithmetic is integral. The columns encode only admissible histogram
differences for the wiring problem. Scaled Chebyshev moments give finite
intervals for each unknown without a coefficient box.
"""
from hashlib import sha256
from math import gcd,comb,prod
from pathlib import Path
from time import process_time,perf_counter
import argparse
from .scan import check
from .scan_search import derive,read,save


def tests(s,r):
    """At bin i compute r^j T_j(2i/r-1), then alternate signs."""
    values=[[1]*(r+1),[2*i-r for i in range(r+1)]]
    for _ in range(2,s+1):
        values.append([2*values[1][i]*values[-1][i]-r*r*values[-2][i] for i in range(r+1)])
    return [[a*(-1)**i for i,a in enumerate(row)] for row in values[:s+1]]


def basis(k,r):
    # Payload has the moments first, histogram next and change of
    # coordinates last. Every operation is integral and reversible.
    n=r-k+1
    weights=tests(n-1,r)
    cols=[]
    for j in range(n):
        power=k+j
        factor=r//gcd(r,power)
        x=[factor*(-1)**i*comb(power,i) for i in range(r+1)]
        vals=[sum(xi*wi for xi,wi in zip(x,w)) for w in weights]
        cols.append(vals+x+[int(i==j) for i in range(n)])
    def reduce(source,target,amount):
        cols[target]=[u-amount*v for u,v in zip(cols[target],cols[source])]
    for row in range(n):
        for j in range(row+1,n):
            while cols[j][row]:
                reduce(j,row,cols[row][row]//cols[j][row])
                cols[j],cols[row]=cols[row],cols[j]
        if cols[row][row]<0:
            cols[row]=[-v for v in cols[row]]
        check(cols[row][row]>0 and not any(cols[row][:row]),"singular moment chart")
        for j in range(row):
            reduce(row,j,(cols[j][row]+cols[row][row]//2)//cols[row][row])
    return cols


def widths(k,r,ceiling):
    n=r-k+1
    cols=basis(k,r)
    return [2*(ceiling-2*r)*r**j//cols[j][j]+1 for j in range(n)]


def census(k,r,ceiling):
    check(2<=k<=r and r-k<=6,"registered width domain")
    limit=ceiling-2*r
    n=r-k+1
    result=dict(k=k,r=r,ceiling=ceiling)
    if limit<2*k:
        return dict(result,skipped="population lower bound",best=None)
    cols=basis(k,r)
    limits=[limit*r**i for i in range(n)]
    visits=[0]*n
    leaves=accepted=0
    best=None
    def descend(j,state,nonzero):
        nonlocal leaves,accepted,best
        if j==n:
            leaves+=1
            if not nonzero or not state[-n]:
                return  # Higher multiplicity at one, or zero.
            x=state[n:n+r+1]
            mass=sum(map(abs,x))
            if mass>limit:
                return
            weighted=sum(i*abs(v) for i,v in enumerate(x))
            check(weighted%r==0,"nonintegral wiring")
            cost=mass+2*abs(weighted//r-mass//2)+2*r
            if cost>ceiling:
                return
            accepted+=1
            z=derive(x,k)
            check(z["cost"]<=cost,"normalization raised cost")
            if best is None or (z["cost"],z["primitive"])<(best["cost"],best["primitive"]):
                best=z
            return
        visits[j]+=1
        col=cols[j]
        # -limit*r^j <= state[j] + t*col[j] <= limit*r^j
        lo=-((limits[j]+state[j])//col[j])
        hi=(limits[j]-state[j])//col[j]
        if not nonzero:
            lo=max(lo,0)  # identify sign pairs by the first nonzero coefficient
        for t in range(lo,hi+1):
            if not t:
                descend(j+1,state,nonzero)
            else:
                descend(j+1,[u+t*v for u,v in zip(state,col)],True)
    descend(0,[0]*len(cols[0]),False)
    return dict(result,columns=cols,visits=visits,leaves=leaves,accepted=accepted,best=best)


def run(source,out,cost=None):
    start,clock=process_time(),perf_counter()
    summary=read(source/"summary.json")
    entries={}
    for k in range(2,15):
        observed=summary[str(k)]
        limit=min(a["cost"] for a in observed.values() if a)
        proof=[census(k,r,limit) for r in range(k,k+7)]
        winner=min((row["best"] for row in proof if row["best"]),
                   key=lambda row:(row["cost"],row["r"],row["primitive"]))
        entries[k]=dict(limit=limit,proof=proof,best=winner)
        print(k,"cap",limit,"best",winner["cost"],"width",winner["r"],
              "leaves",sum(row.get("leaves",0) for row in proof),flush=True)
    save(out,dict(sha256=sha256((source/"summary.json").read_bytes()).hexdigest(),entries=entries))
    if cost:
        save(cost,dict(cpu=process_time()-start,elapsed=perf_counter()-clock))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("results/scan-search"))
    p.add_argument("--out",type=Path,default=Path("build/scan-bound.json"))
    p.add_argument("--cost",type=Path)
    args=p.parse_args()
    run(args.source,args.out,args.cost)
