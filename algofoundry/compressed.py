"""Uniform one-percent recovery with a certified tolerance gap.

Approximate *all* candidate objectives by the same positive polynomial
on a short description of a central interval. The original binomial
row, the coefficients and even the central band need not be expanded.
"""
from fractions import Fraction as F
from math import comb,factorial,isqrt
from pathlib import Path
import argparse
import json

from .missing import Profile,first_true
from .scan import check
from .scan_search import save

TARGET=F(101,100)


def truncation(n,p):
    """Last included term. Use an even truncation with a small first tail."""
    check(type(n) is int and n>=4 and type(p) is int and p>=8,"need N>=4 and p>=8")
    m,q=divmod(n,2)
    L=p+9
    K=min(m,isqrt(7*n*L//10))
    scale=(1<<L)*16*(L+1)*(isqrt(L)+2)
    u=v=1
    for j in range(1,K+1):
        u*=(K-j+1)*(K+q+j-1)
        v*=j*(m+q+j)
        if j%2 and scale*u<=v and K*(K+q)<=(j+1)*(m+q+j+1):
            return K,j-1
    return K,K


def coefficients(n,J):
    """Power coefficients in x^2 with x=2i-N. A common scale is implicit."""
    m,q=divmod(n,2)
    a=[1]
    scale=1
    for j in range(J-1,-1,-1):
        r=(2*j+q)**2
        scale*=4*(j+1)*(m+q+j+1)
        a=[scale+r*a[0]]+[r*z-y for y,z in zip(a,a[1:])]+[-a[-1]]
    return scale,a


def primitive(coefficients,exponent,D):
    """Construct P with P(x+1)-P(x-1)=D*x**exponent*R(x*x)."""
    b=([0]*(exponent//2))+list(coefficients)
    parity=exponent%2
    residual=[D*z for z in b]
    poly=[0]*(len(b)+parity)
    for j in range(len(b)-1,-1,-1):
        k=2*j+parity+1
        v,rem=divmod(residual[j],2*k)
        check(not rem,"nonintegral primitive")
        poly[k//2]=v
        for i in range(j):
            residual[i]-=2*v*comb(k,2*i+parity)
    return poly


def evaluate(poly,x):
    y=0
    for a in reversed(poly):
        y=y*x+a
    return y


class Compressed(Profile):
    """Reuse the exact rank geometry, replacing each interval sum."""
    def __init__(self,n,p=16):
        self.K,self.J=truncation(n,p)
        self.N=n
        self.p=p
        m=n//2
        self.left=m-self.K
        self.right=n-self.left
        self.lo=max(self.left,2)
        self.hi=self.right
        self.visits=self.queries=self.integers=0
        self.cache={}
        self.moment_evaluations=0
        self.anchor=0
        self.error=F(1,1<<(p+4))
        # Full support and no omitted terms imply an exact surrogate.
        if self.K==self.J==m:
            self.error=F(0)
        self.small=TARGET*(1-self.error)/(1+self.error)
        self.large=TARGET*(1+self.error)/(1-self.error)
        self.scale,a=coefficients(n,self.J)
        d=2*self.J+3
        D=(1<<d)*factorial(d)
        self.scale*=D
        if self.left==0:
            self.anchor=4*n*(n-1)*D*evaluate(a,n*n)
        self.polys=[primitive(a,t,D) for t in range(3)]
        self.all=self.stats(self.lo,self.hi)
        self.total=self.all[0]
        check(self.total>0 and self.anchor>=0,"nonpositive surrogate")

    def prefix_moments(self,i):
        # Endpoint x+1, no absolute origin is required. Clamp to support.
        i=min(self.hi,max(self.lo-1,i))
        if i in self.cache:
            return self.cache[i]
        x=2*i-self.N+1
        P,Q,R=self.polys
        x2=x*x
        a,b,c=x*evaluate(P,x2),evaluate(Q,x2),x*evaluate(R,x2)
        n=self.N
        u=n*(n-2)*a
        entry=(u+2*(n-1)*b+c,n*n*a-c,(n-1)*(u+2*b-c))
        self.cache[i]=entry
        self.moment_evaluations+=1
        return entry

    def stats(self,l,r):
        if l>r:
            return 0,0,0
        u=self.prefix_moments(r)
        v=self.prefix_moments(l-1)
        return u[0]-v[0],u[1]-v[1],u[2]-v[2]

    def median(self,v,C):
        # Only nonzero weights are included. Strict tie order is unchanged.
        m=min(self.hi,max(self.lo,self.valley(v,C)))
        def enough(i):
            self.queries+=1
            lo,hi=self.interval(v,C,i)
            return 2*(self.prefix_moments(hi)[0]-self.prefix_moments(lo-1)[0])>=self.total
        a=m-first_true(0,m-self.lo,lambda j:enough(m-j))
        b=first_true(m+1,self.hi,enough)
        if a<self.lo:
            check(b<=self.hi,"no median")
            return b
        if b>self.hi:
            return a
        return a if self.level(v,C,a)<self.level(v,C,b) else b

    def real_row(self,v,C=1):
        self.visits+=1
        j=self.median(v,C)
        w=self.level(v,C,j)
        d,a,b=self.signed_sums(*self.interval(v,C,j))
        numerator=abs(v)*self.anchor+d*w-a*C-b*v
        slope=(self.anchor if v>=0 else -self.anchor)+d*F((self.N-1)*(self.N-j),j)-b
        return numerator,w,slope

    def cost(self,v,w,C):
        return super().cost(v,w,C)+(self.anchor-1)*abs(v)

    def excluded(self,origin,cap,C):
        # An ordered list of median indices certifies all rows visited
        # at the previous depth. The reader checks the subgradient.
        start=(C*origin).__floor__()
        sides=[]
        for v,step in ((start,-1),(start+1,1)):
            side=[]
            while True:
                j=self.median(v,C)
                side.append(j)
                val,w,_=self.real_row(v,C)
                if val>C*cap:
                    break
                lower=w.__floor__()
                if any(self.cost(v,t,C)<=C*cap for t in {lower,w.__ceil__()}):
                    return None
                v+=step
            sides.append(side)
        return sides

    def solve(self):
        norm,origin,companion=self.optimum()
        check(norm>0,"singular norm")
        # The first acceptable depth is monotone by scaling. Search
        # only below the first success to bound the row count.
        a=0
        while True:
            pair=self.at_gain(origin,norm*self.small,1<<a)
            if pair is not None:
                break
            a+=1
        exact=True
        sides=[]
        if a:
            prev=1<<(a-1)
            sides=self.excluded(origin,norm*self.large,prev)
            if sides is None:
                exact=False
                sides=self.excluded(origin,norm*self.small,prev)
                check(sides is not None,"first acceptable depth changed")
        cert=dict(width=self.N,precision=self.p,terms=1+self.J,radius=self.K,
                  upper=a,minimum=a if exact else None,integer=list(pair),
                  real=[str(origin),str(companion)],medians=sides)
        work=dict(rows=self.visits,queries=self.queries,integers=self.integers,
                  endpoints=self.moment_evaluations,
                  degree=2*self.J,scale_bits=self.scale.bit_length(),
                  peak_coefficient_bits=max(abs(v).bit_length() for r in self.polys for v in r))
        return cert,work


def design(n,p=16):
    return Compressed(n,p).solve()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("width",type=int)
    ap.add_argument("--precision",type=int,default=16,help="exclude shallower depths at excess .01 - 2^-p")
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    try:
        cert,work=design(args.width,args.precision)
        if args.out:
            args.out.parent.mkdir(parents=True,exist_ok=True)
            save(args.out,cert)
        print(json.dumps(dict(certificate=cert,work=work),indent=2))
    except (OSError,ValueError) as exc:
        ap.error(str(exc))
