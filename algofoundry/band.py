"""Rigorous sublinear-width calculation for one missing sample.

Substitute outward rounded weights in the central positive-part formula
for the augmented norm. Every lower line holds for all (v,w). An upper
bound requires an additional sign check outside the retained indices.
The calculation can abstain. It never allocates the Pascal row.
"""
from fractions import Fraction as F
from math import isqrt
from pathlib import Path
import argparse
import json
from .scan import check
from .scan_search import save


class Unresolved(ArithmeticError):
    pass


def require(test,reason):
    if not test:
        raise Unresolved(reason)


def ceil(a,b):
    return -(-a//b)


def central(n,scale):
    """Enclose 2**-n binom(n,floor(n/2)) by Wallis ratios."""
    m=n//2
    # Certified independently in verification/band.py.
    a=314159265358979323846264338327950288419716939937510
    pi0,pi1=F(a,10**50),F(a+1,10**50)
    lo=m+F(1,4)+F(1,32*(m+1))
    hi=m+F(1,4)+F(1,32*m)
    l=isqrt((scale**2/(pi1*hi)).__floor__())
    u=isqrt((scale**2/(pi0*lo)).__floor__())+1
    if n%2:
        l=l*n//(n+1)
        u=ceil(u*n,n+1)
    return l,u


class Profile:
    def __init__(self,N):
        check(type(N) is int and N>=100,"need at least 100 observations")
        self.n=N
        self.h=N-4
        self.D=1<<(3*N.bit_length()+80)
        self.total_queries=0
        self.tests=0
        c=N-2
        left=c//2
        low,high=central(c,self.D)
        self.begin=(N-isqrt(9*N)+1)//2
        self.end=N-self.begin
        probs={}
        for k in range(left,self.begin-3,-1):
            probs[k]=low,high
            probs[c-k]=low,high
            low=low*k//(c+1-k)
            high=ceil(high*k,c+1-k)
        self.entries=[]
        for i in range(self.begin,self.end+1):
            r=i*(i-1)
            a=i*(N-i)
            b=(N-1)*(N-i)*(i-1)
            low,high=probs[i-2]
            self.entries.append((a,b,r,low//r,ceil(high,r)))
        require(2*sum(u*r for a,b,r,u,v in self.entries)>self.D,"insufficient central mass")

    def line(self,v,C=1):
        """Minimize the lower profile in w and obtain its supporting line in v."""
        self.total_queries+=1
        v=F(v)
        d=v.denominator
        x=v.numerator
        order=sorted((F(a*C*d+b*x,r*d),i) for i,(a,b,r,_,_) in enumerate(self.entries))
        fixed=self.D*C
        slope=(self.n-3)*self.D
        remaining=self.D
        for w,i in order:
            a,b,r,lo,_=self.entries[i]
            if 2*lo*r>=remaining:
                # The derivative in w can be made zero by using
                # the fraction remaining/(2*lo*r) of this term.
                return w,F(fixed*r-remaining*a*C,r*self.D),F(slope*r-remaining*b,r*self.D)
            fixed-=2*lo*a*C
            slope-=2*lo*b
            remaining-=2*lo*r
        raise Unresolved("missing median")

    def price(self,v,w,C,upper):
        """The normalized augmented norm J, with one-sided rounding."""
        self.tests+=1
        n=self.n
        h=self.h
        v,w=F(v),F(w)
        d=v.denominator*w.denominator
        x,y=int(d*v),int(d*w)
        if upper:
            def sign(i):
                return ((n-i)*(n-i-1)*x-i*(n-i)*(C*d+(n-2)*x)+i*(i-1)*y)
            l,r=self.begin,self.end
            require(max(sign(0),sign(l-1),sign(r+1),sign(n))<=0,"outside endpoint")
            if sign(0)+sign(2)<2*sign(1):
                require(sign(l-1)>=sign(l-2) and sign(r+1)>=sign(r+2),"outside slope")
        total=self.D*(C*d+(n-3)*x-y)
        gain=C*d
        for a,b,r,lo,hi in self.entries:
            q=r*y-a*gain-b*x
            if q>0:
                total+=2*q*(hi if upper else lo)
        return F(total*h*n,4*gain*self.D)

    def real(self):
        n,h=self.n,self.h
        def probe(v):
            w,a,b=self.line(v)
            return v,w,a,b
        def loc(t):
            return F(2*t-h*n,h*h*n)
        for j in range(5):
            left,right=probe(loc(-16<<j)),probe(loc(16<<j))
            if left[3]<0<right[3]:
                break
        else:
            raise Unresolved("could not bracket real profile")
        for _ in range(2*n.bit_length()+12):
            v=(right[2]-left[2])/(left[3]-right[3])
            w,a,b=self.line(v)
            bound=(left[2]+left[3]*v)*F(h*n,4)
            high=self.price(v,w,1,True)
            require(0<bound<=high,"inconsistent profile")
            if high-bound<F(1,n*n) or not b:
                break
            if b<0:
                left=v,w,a,b
            else:
                right=v,w,a,b
        require(high<F(99,100),"gain bound unavailable")
        return bound,high,[str(v),str(w)],[str(left[0]),str(right[0])]

    def limits(self,C):
        # From J<=1, |alpha|<=1 and |t|<=2. Write T=delta sqrt(N).
        m=2*isqrt(self.n)+4
        radius=2*C*m//(self.h*self.n)
        return ceil(-C-radius,self.h),(-C+radius)//self.h

    def search(self):
        L,U,pair,lines=self.real()
        max_cost=F(101,100)*L-F(1,100*self.n**4)
        old_limit=F(101,100)*U
        C=1
        visits=0
        while C<=8*self.n**2*isqrt(self.n):
            i,j=self.limits(C)
            excluded=True
            for v in range(i,j+1):
                visits+=1
                w,_,_=self.line(v,C)
                for t in sorted({w.__floor__(),w.__ceil__()}):
                    lower=self.price(v,t,C,False)
                    if lower>old_limit:
                        continue
                    excluded=False
                    try:
                        upper=self.price(v,t,C,True)
                    except Unresolved:
                        continue
                    if upper<=max_cost:
                        return dict(width=self.n,bits=C.bit_length()-1,integer=[v,t],
                                    real=pair,lines=lines,
                                    work=dict(visited=visits,medians=self.total_queries,
                                              tests=self.tests,terms=len(self.entries)))
            require(excluded,"could not separate the gains")
            C*=2
        raise Unresolved("no witness within the depth cap")


def design(n):
    try:
        return Profile(n).search()
    except Unresolved as e:
        return dict(width=n,bits=None,reason=str(e))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("width",type=int)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    answer=design(args.width)
    if args.out:
        args.out.parent.mkdir(exist_ok=True,parents=True)
        save(args.out,answer)
    print(json.dumps(answer,indent=2))
