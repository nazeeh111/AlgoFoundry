"""Check a very wide filter without its coefficients or any floating point.

Assumes the inequalities proved in docs/wide-certificate.md. No design
code, special functions, scientific library or prefix table is used.
"""
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt
from pathlib import Path
import argparse
import json


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def atan(q,D):
    lo=hi=0
    h=q
    j=0
    while True:
        a=D//(h*(2*j+1))
        if not a:
            return lo-1,hi+1
        if j%2:
            lo-=a+1
            hi-=a
        else:
            lo+=a
            hi+=a+1
        h*=q*q
        j+=1


def half_mass(D):
    a,b=atan(5,D)
    v,w=atan(239,D)
    return isqrt((8*a-2*w)*D),isqrt((8*b-2*v)*D)+1


def gaussian(x,D):
    """Bounds times D for integral from 0 to x/D and exp(-(x/D)^2/2)."""
    check(0<x<D,"series domain")
    a=b=D
    elo=ehi=D
    ilo=ihi=x
    j=0
    while b>1:
        j+=1
        k=2*j*D*D
        a=a*x*x//k
        b=-((-b*x*x)//k)
        area_lo=x*a//((2*j+1)*D)
        area_hi=-((-x*b)//((2*j+1)*D))
        if j%2:
            elo-=b
            ehi-=a
            ilo-=area_hi
            ihi-=area_lo
        else:
            elo+=a
            ehi+=b
            ilo+=area_lo
            ihi+=area_hi
    # Alternating tails after the last included term have magnitude
    # at most one unit on this scale. So do the integrated tails.
    return ilo-1,ihi+1,elo-1,ehi+1


@lru_cache(None)
def certify(p,k,rs):
    check(type(p) is int and p>=10 and type(k) is int and len(rs)==3 and
          all(type(z) is int for z in rs),"constant format")
    den=10**p
    unit=10**(13+len(str(p)))
    D=den*10**5*unit
    lo,hi=F(k-1,den),F(k+2,den)
    check(F(1,5)<lo<hi<F(2001,10000),"phase bracket")
    w,z=half_mass(D)
    def value(t,r):
        # Enclose the median radius by strict inequalities at two endpoints.
        u=(r-1)*unit
        v=(r+2)*unit
        h=int(t*D/2)
        check(2*h==D*t,"phase precision")
        aa,ab,ac,ad=gaussian(u-h,D)
        ba,bb,bc,bd=gaussian(u+h,D)
        ca,cb,cc,cd=gaussian(v-h,D)
        da,db,dc,dd=gaussian(v+h,D)
        check(ab+bb<w<=z<ca+da,"median bracket")
        return (u+h)*cc+(u-h)*dc,(v+h)*ad+(v-h)*bd
    y0,y1=value(F(0),rs[0])
    x0,x1=value(lo,rs[1])
    z0,z1=value(hi,rs[2])
    check(F(85734,100000)<F(y0,z*D)<=F(y1,w*D)<F(85735,100000),"normal optimum")
    check(100*x1<101*y0 and 101*y1<100*z0,"phase signs")
    # The median radius for a fixed mass increases with the offset.
    low=1+lo**2/4-F(rs[2]+2,den*10**5)**2
    high=1+hi**2/4-F(rs[1]-1,den*10**5)**2
    check(F(54,100)<low<high<F(56,100),"constant shift")
    return lo,hi,low,high


def enclosure(data):
    return certify(data["digits"],data["critical"],tuple(data["radii"]))


def verify(r):
    N=r["width"]
    check(type(N) is int and N>=4,"width")
    h=N-4
    a=r["upper"]
    if r["route"]=="small":
        check(N<65536 and r["minimum"] is None and a is None and r["integer"] is None,
              "small-width answer")
        return "abstain"
    check(type(a) is int and 0<a<=3*N.bit_length()+2,"depth")
    check(r["minimum"] is None or (type(r["minimum"]) is int and r["minimum"]==a),"answer")
    v,w=r["integer"]
    check(type(v) is int and type(w) is int,"integer pair")
    C=1<<a
    if r["route"]=="power":
        check(h>=8192 and not (h&(h-1)) and C*2==h*h and r["minimum"]==a and
              2*v==-h and w==v-1,"power progression")
        return "exact"
    check(r["route"]=="normal" and N>=65536,"invalid normal test")
    p=r["proof"]["digits"]
    check(type(p) is int and 10<=p<=N.bit_length()+20,"oversized proof")
    t0,t1,b0,b1=enclosure(r["proof"])
    check((b1-b0)*N<=1,"insufficient constant precision")
    root=isqrt(N)
    factor=F(h,2*C)
    check(2*abs(C+h*v)<=h,"phase not nearest")
    tau=factor*N/2
    alpha=(C+(N-3)*v-w)*tau
    B=tau/2+F(1,N)
    check(25*tau<=2 and max(abs(alpha-b0),abs(alpha-b1))<=B,"constant term")
    loss=25*(B**2+F(8,25*root)+F(38,N))
    check(loss<=F(7,100) and t0-factor*abs(C+h*v)*(root+1)-F(5,4*root)>=loss,
          "upper gain not certified")
    if r["minimum"] is None:
        return "upper"
    previous=C//2
    r0=previous%h
    phase=F(h*root*min(r0,h-r0),2*previous)
    check(4*previous<h*N or phase>=t1+F(6,root)+F(500,N),"lower gain not excluded")
    return "exact"


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",type=Path,nargs="+")
    for path in p.parse_args().files:
        record=json.loads(path.read_bytes())
        print(path.name,verify(record),record["upper"])
