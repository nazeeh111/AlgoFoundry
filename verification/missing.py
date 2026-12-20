"""Check a compact four-coefficient precision certificate from scratch.

No learned weights, interpolation solver, prefix table or fast median.
"""
from fractions import Fraction as F
from pathlib import Path
import argparse
import json


def check(ok,message):
    if not ok:
        raise ValueError(message)


def system(n):
    # Coefficient rows of (1-z)^(n-2) times 1+(n-2)z, z and z^2.
    poly=[1]
    for j in range(1,n-1):
        poly.append(-poly[-1]*(n-1-j)//j)
    poly+=[0,0]
    for i in range(n+1):
        v=poly[i]+(n-2)*poly[i-1]
        c=poly[i-1]
        w=poly[i-2]
        if i==1:
            check((v,c,w)==(0,1,0),"invalid required coefficient")
        else:
            yield v,c,w


def actual(rows,v,c,w):
    return sum(abs(a*v+b*c+d*w) for a,b,d in rows)


def real_bound(rows,v,w):
    # A signed subgradient perpendicular to both free signal directions
    # proves a global minimum over the real plane.
    zeros=[]
    s=t=0
    for a,b,d in rows:
        r=a*v+b+d*w
        if r:
            sign=1 if r>0 else -1
            s+=sign*a
            t+=sign*d
        else:
            zeros.append((a,d))
    check(len(zeros)==2,"certificate expects a real vertex")
    (a,b),(c,d)=zeros
    det=a*d-b*c
    check(det and abs(c*t-d*s)<=abs(det) and abs(b*s-a*t)<=abs(det),
          "no annihilating bounded signs")
    return actual(rows,v,1,w)


def median(rows,v,gain):
    # Directly sort all rational zero crossings by the last coefficient.
    items=sorted((F(-a*v-b*gain,d),abs(d)) for a,b,d in rows if d)
    total=sum(x[1] for x in items)
    for root,weight in items:
        total-=2*weight
        if total<=0:
            return root
    raise ValueError("no median")


def certificate(record):
    n,a=record["width"],record["bits"]
    check(type(n) is int and n>=4 and type(a) is int and 0<=a<=2*n+10,"grid or gain")
    check(len(record["integer"])==2 and all(type(x) is int for x in record["integer"]),
          "nonintegral proposed pair")
    check(len(record["real"])==2 and all(type(x) is str for x in record["real"]),"real pair")
    x,y=map(F,record["real"])
    p,q=record["integer"]
    rows=list(system(n))
    best=real_bound(rows,x,y)
    limit=best*F(101,100)
    target=1<<a
    cost=actual(rows,p,target,q)
    check(best>=1 and cost<=limit*target,"upper formula fails")
    calls=tests=0
    if a:
        c=target//2
        start=(x*c).__floor__()
        for j,step in ((start,-1),(start+1,1)):
            while True:
                calls+=1
                root=median(rows,j,c)
                if actual(rows,j,c,root)>c*limit:
                    break
                for w in {root.__floor__(),root.__ceil__()}:
                    tests+=1
                    check(actual(rows,j,c,w)>c*limit,"one bit earlier works")
                j+=step
    return dict(bits=a,medians=calls,pairs=tests,excess=cost/(target*best)-1)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs="+",type=Path)
    args=parser.parse_args()
    for f in args.files:
        item=json.loads(f.read_text())
        r=certificate(item)
        print("width",item["width"],"minimum",r["bits"],"previous rows checked",r["medians"])
