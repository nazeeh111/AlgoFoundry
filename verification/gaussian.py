"""Rational certificates of separation for Gaussian L1 extremal polynomials.

Uses rational surrogates for the proposed sign changes. No root finder,
special functions or numerical linear algebra is needed for verification.
"""
from fractions import Fraction as F
from functools import lru_cache
from math import factorial,isqrt,prod
from pathlib import Path
import argparse
import json


def require(valid,why):
    if not valid:
        raise ValueError(why)


def multiply(f,a,b):
    return [a*u+b*v for u,v in zip(f+[0],[0]+f)]


def add(*intervals):
    return tuple(map(sum,zip(*intervals)))


def times(c,interval):
    a,b=interval
    return (c*a,c*b) if c>=0 else (c*b,c*a)


def atan_inverse(q):
    a=sum(F((-1)**i,(2*i+1)*q**(2*i+1)) for i in range(30))
    return a,a+F(1,61*q**61)


@lru_cache(None)
def total_even():
    # Machin's identity, then an outward rounded square root of pi/2.
    lo,hi=add(times(8,atan_inverse(5)),times(-2,atan_inverse(239)))
    scale=10**32
    return F(isqrt(int(lo*scale**2)),scale),F(isqrt(int(hi*scale**2))+1,scale)


@lru_cache(None)
def head(x):
    # Taylor's theorem on [0,x] for exp(-t^2/2) and its integral.
    require(0<x<=4,"witness interval")
    z=-x*x/2
    term=F(1)
    e=F(0)
    area=F(0)
    for i in range(96):
        e+=term
        area+=term*x/(2*i+1)
        term*=z/(i+1)
    scale=10**40
    def outward(a,b):
        return F(int(a*scale)-1,scale),F(int(b*scale)+1,scale)
    return outward(e,e+term),outward(area,area+x*term/193)


def hermite(j,x):
    a,b=F(1),x
    for i in range(j):
        a,b=b,x*b-(i+1)*a
    return a


def correlation(j,roots):
    # Integral of H_j times the alternating sign test on the positive
    # half-line, without the common normalizing constant. Tail sign +.
    sign=(-1)**len(roots)
    if not j:
        out=total_even()
        for x in roots:
            out=add(out,times(2*sign,head(x)[1]))
            sign=-sign
        return out
    at_zero=sign*hermite(j-1,F(0))
    out=at_zero,at_zero
    for x in roots:
        out=add(out,times(-2*sign*hermite(j-1,x),head(x)[0]))
        sign=-sign
    return out


def monic(s,roots):
    q=[F(1)] if s%2==0 else [F(0),F(1)]
    for x in roots:
        q=multiply(multiply(q,-x,1),x,1)
    require(len(q)==s+1 and q[-1]==1,"degree")
    # x^n = sum n! H_(n-2j) / (2^j j! (n-2j)!).
    return [sum(q[i]*F(factorial(i),factorial(j)*factorial((i-j)//2)*2**((i-j)//2))
                for i in range(j,s+1,2)) for j in range(s+1)]


def coefficient_bound(s,j):
    # |E Q(Z) exp(itZ)| <= E |Q(Z)| for real t. Interpolate at
    # t=1,...,m after dividing by (it)^(2+s mod 2), using exp(1)<3.
    m,b=s//2,2+s%2
    require(b<=j<=s and (j-b)%2==0,"Hermite index")
    total=F(0)
    for t in range(1,m+1):
        card=[F(1)]
        for v in range(1,m+1):
            if v!=t:
                card=multiply(card,F(-v*v,t*t-v*v),F(1,t*t-v*v))
        total+=abs(card[(j-b)//2])*F(3**((t*t+1)//2),t**b)
    # The unnormalized half-line integral is sqrt(pi/2) times the expectation.
    return total


def certificate(s,record):
    restricted,trial=([F(a) for a in row] for row in record)
    for xs in (restricted,trial):
        require(len(xs)==s//2 and xs==sorted(set(xs)) and min(xs)>0 and max(xs)<=4,
                "invalid sign changes")
    coefficients=monic(s,trial)
    _,upper=add(*(times(a,correlation(j,trial)) for j,a in enumerate(coefficients) if a))
    signal=correlation(s,restricted)[0]
    penalty=sum(coefficient_bound(s,j)*max(map(abs,correlation(j,restricted)))
                for j in range(s-2,1,-2))
    lower=signal/(1+penalty)
    require(upper>0 and lower*100>upper*101,"gap is too small")
    return lower,upper


def run(src,out=None):
    records=json.loads(src.read_bytes())
    require(set(records)==set(map(str,range(2,11))),"missing order")
    results={}
    for s in range(2,11):
        low,high=certificate(s,records[str(s)])
        scale=10**6
        ratio=F(int(low/high*scale),scale)
        results[s]=dict(restricted_lower=str(F(int(low*scale),scale)),
                        full_upper=str(F(int(high*scale)+1,scale)),ratio_lower=str(ratio))
        print(s,f"{float(ratio):.6f}",flush=True)
    if out:
        raw=(json.dumps(results,sort_keys=True,separators=(",",":"))+"\n").encode()
        if out.exists():
            require(out.read_bytes()==raw,"different rational bounds")
        else:
            out.write_bytes(raw)
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src",type=Path,default=Path("results/gaussian-witnesses.json"))
    parser.add_argument("--out",type=Path,default=Path("results/gaussian-bounds.json"))
    run(**vars(parser.parse_args()))
