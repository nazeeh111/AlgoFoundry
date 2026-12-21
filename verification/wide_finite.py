"""Check finite minimum-depth results by affine bounds in the original chart.

Instead of a prefix table, use the total of each binomial row and exact
signed corrections on its central segment. Read the mathematical proof
in docs/wide-certificate.md for the unbounded tails of the progressions.
"""
from fractions import Fraction as F
from math import comb,isqrt
from pathlib import Path
import argparse
import json


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify(item):
    n,a=item["width"],item["bits"]
    check(type(n) is int and type(a) is int and 100<=n<=200000 and 1<=a<=80,"size")
    h=n-4
    lo=(n-isqrt(9*n)+1)//2
    hi=n-lo
    total=1<<(n-2)
    # Signed augmented coefficients, with the alternating factor removed.
    # Precompute triples on the local interval. No Gaussian approximation.
    v0,v1=comb(n-2,lo-2),comb(n-2,lo-1)
    cols=[]
    for j in range(lo,hi+1):
        v2=(n-1-j)*v1//j
        cols.append((-v1,v2-(n-2)*v1,v0))
        v0,v1=v1,v2

    def polynomial(i,C,v,w):
        return (n-i)*(n-1-i)*v-i*(n-i)*(C+(n-2)*v)+i*(i-1)*w

    def norm(C,v,w):
        def f(i):
            return polynomial(i,C,v,w)
        # Outside this band the quadratic is nonpositive. Verify both
        # endpoint maxima for convex quadratics and the slope for concave ones.
        check(max(f(0),f(lo-1),f(hi+1),f(n))<=0,"outside sign")
        if f(0)+f(2)<2*f(1):
            check(f(lo-1)>=f(lo-2) and f(hi+1)>=f(hi+2),"outside slope")
        price=C+(n-3)*v-w
        result=price*total
        for i,(x,y,z) in enumerate(cols,lo):
            if f(i)>0:
                result+=2*(C*x+v*y+w*z)
        return result

    def line(C,v,pivot):
        # Only the signs on the central interval need to be chosen.
        # The extension by -1 outside is always a valid lower bound.
        check(type(pivot) is int and lo<=pivot<=hi,"pivot")
        x,y,z=cols[pivot-lo]
        w=F(-C*x-v*y,z)
        X,Y,Z=total,(n-3)*total,-total
        ties=[]
        for i,(x,y,z) in enumerate(cols,lo):
            term=polynomial(i,C,v,w)
            if term>0:
                X+=2*x
                Y+=2*y
                Z+=2*z
            elif term==0:
                ties.append((x,y,z))
        X0,Y0,Z0=map(sum,zip(*ties))
        alpha=F(-Z,Z0)
        check(0<=alpha<=2 and Z+alpha*Z0==0,"invalid subgradient")
        return X+alpha*X0,Y+alpha*Y0,w

    planes=[]
    upper=[]
    for r in item["real"]:
        v=F(r["v"])
        check(2*r["T"]==h*n*(1+h*v),"real coefficient")
        A,B,w=line(1,v,r["index"])
        check(w==F(r["w"]),"wrong second coefficient")
        planes.append((A,B))
        upper.append(norm(1,v,w))
    (L,b),(R,d)=planes
    check(b<=0<=d and b<d,"real crossing")
    lower=(L*d-R*b)/(d-b)
    cap_lo=F(101,100)*(lower-1)
    cap_hi=F(101,100)*(min(upper)-1)
    check(0<cap_lo<=cap_hi,"real bounds")
    v,w=item["integer"]
    C=1<<a
    check(type(v) is int and type(w) is int and norm(C,v,w)-C<=cap_lo*C,"bad numerator")
    q=C//2
    left=-q//h
    for i,pivot in enumerate(item["cuts"]):
        z=left+i
        A,B,_=line(q,z,pivot)
        check(B*(2*i-1)>=0 and A*q+B*z-q>q*cap_hi,"previous gain not excluded")
    check(len(item["cuts"])==2,"missing half-line")
    return dict(width=n,bits=a,pivots=[r["index"] for r in item["real"]]+item["cuts"],
                real_gap_ppb=int(10**9*(cap_hi-cap_lo)/cap_lo),
                slack_ppb=int(10**9*(1-(norm(C,v,w)-C)/(cap_lo*C))))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",nargs="+",type=Path)
    for f in p.parse_args().files:
        print(verify(json.loads(f.read_bytes())))
