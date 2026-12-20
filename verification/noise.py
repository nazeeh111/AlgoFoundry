"""Small standalone verifier for exact noise-limited signal formulas.

Usage: python3 -I verification/noise.py CERTIFICATE.json [more files]
No ML library, optimizer, enumeration program or matrix package required.
"""
from fractions import Fraction as F
from math import comb,factorial,prod
from pathlib import Path
import argparse
import json


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def apply(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def difference(x,sign):
    return [v+sign*w for v,w in zip(x+[0],[0]+x)]


def responses(k,future):
    if future:
        return [sum((-a)**j for a in future) for j in range(k+1)]
    return [0]*k+[(-1)**k*factorial(k)]


def legal_moments(row,goal,gain):
    return all(sum(v*i**j for i,v in enumerate(row))==gain*a for j,a in enumerate(goal))


def real_optimum(record,k,n,w,goal):
    sites=record["support"]
    check(len(sites)==k+1 and all(type(i) is int and 0<=i<=n for i in sites)
          and sites==sorted(set(sites)),"support")
    f=list(map(F,record["dual"]))
    check(len(f)==n+1 and all(abs(a)<=b for a,b in zip(f,w)),"invalid dual")
    tail=f
    for _ in range(k+1):
        tail=[b-a for a,b in zip(tail,tail[1:])]
    check(not any(tail),"dual polynomial degree")
    x=[F(0)]*(n+1)
    for i in sites:
        # Evaluate the requested response on each Lagrange polynomial.
        p=[1]
        for j in sites:
            if j!=i:
                p=[a-j*b for a,b in zip([0]+p,p+[0])]
        x[i]=F(apply(p,goal),sum(a*i**j for j,a in enumerate(p)))
    check(legal_moments(x,goal,1),"wrong interpolation")
    cost=apply(w,map(abs,x))
    check(cost==apply(f,x)==F(record["real"])>0,"duality gap")
    return cost


def basis(k,n):
    # Unit triangular in 1+z. The columns span precisely the
    # integer polynomial differences divisible by (1-z)^(k+1).
    x=[1]
    for _ in range(k+1):
        x=difference(x,-1)
    table=[]
    for j in range(n-k):
        offset=(n-k-1-j)//2
        v=[0]*offset+[a*(-1)**offset for a in x]
        table.append(v+[0]*(n+1-len(v)))
        x=difference(x,1)
    return table


def certificate(record):
    k,n,a=record["k"],record["n"],record["bits"]
    check(all(type(i) is int for i in (k,n,a)) and 1<=k<n and a>=0,"grid or gain")
    w,future=record["noise"],record["future"]
    check(len(w)==n+1 and all(type(v) is int and v>0 for v in w+future),"weights")
    goal=responses(k,future)
    r=real_optimum(record,k,n,w,goal)
    tol=F(record["tolerance"])
    check(tol>=0,"negative tolerance")
    limit=r*(1+tol)
    x=record["numerator"]
    check(len(x)==n+1 and all(type(v) is int for v in x),"integer witness")
    check(legal_moments(x,goal,1<<a) and apply(w,map(abs,x))<=limit*(1<<a),
          "infeasible numerator")
    if not a:
        check(record["proof"] is None,"redundant proof")
        return 0
    gain=1<<(a-1)
    # Find the unique supported solution at nodes 0..k by interpolation.
    # In this problem it must have integer coordinates.
    base=[]
    for i in range(k+1):
        q=[1]
        for j in range(k+1):
            if i!=j:
                q=[y-j*z for y,z in zip([0]+q,q+[0])]
        v=F(gain*apply(q,goal),prod(i-j for j in range(k+1) if i!=j))
        check(v.denominator==1,"bad integral origin")
        base.append(int(v))
    base+=[0]*(n-k)
    check(legal_moments(base,goal,gain),"invalid origin")
    columns=basis(k,n)
    check(all(legal_moments(col,[0]*(k+1),1) for col in columns),"non-null change")

    def visit(node,origin,remaining):
        j,lower,upper,children=node
        check(type(j) is int and j in remaining and isinstance(children,list),"branch")
        rest=remaining-{j}
        bounds=[]
        for sign,recorded in ((-1,lower),(1,upper)):
            den,*q=recorded
            check(len(q)==len(w) and all(type(b) is int for b in recorded) and den>0 and
                  all(abs(b)<=den*t for b,t in zip(q,w)),"invalid inequality")
            check(all(apply(q,columns[t])==0 for t in rest),"remaining nuisance coefficient")
            slope=apply(q,columns[j])
            check(sign*slope>0,"wrong bound orientation")
            # q . (origin + z column_j) <= den * gain * limit
            b=den*gain*limit-apply(q,origin)
            value=b/slope
            bounds.append(value.numerator//value.denominator if sign==1 else
                          -((-value.numerator)//value.denominator))
        lo,hi=bounds
        check(len(children)==max(0,hi-lo+1),"uncovered integer choice")
        check(rest or not children,"last integer is feasible")
        count=1
        for t,child in enumerate(children,lo):
            adjusted=[v+t*c for v,c in zip(origin,columns[j])]
            count+=visit(child,adjusted,rest)
        return count

    return visit(record["proof"],base,set(range(n-k)))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",nargs="+",type=Path)
    entries=p.parse_args().files
    total=0
    for path in entries:
        doc=json.loads(path.read_bytes())
        nodes=certificate(doc)
        total+=nodes
        print(path.name,doc["bits"],"bits,",nodes,"proof nodes")
    print(len(entries),"verified,",total,"proof nodes")
