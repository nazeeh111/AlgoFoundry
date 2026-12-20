"""Recover site 1 through degree N-3 with least one-percent dyadic precision.

The N observed sites are 0 and 2,...,N. For any gain C the augmented
polynomial is (1-z)^(N-2) times v + (C+(N-2)v)z + w z^2. Minimize in
w by an exact weighted median. A binomial prefix table replaces sorting.
"""
from fractions import Fraction as F
from pathlib import Path
import argparse
import json

from .scan import check
from .scan_search import save


def first_true(a,b,predicate):
    """First true position in [a,b], or b+1."""
    lo,hi=a,b+1
    while lo<hi:
        mid=(lo+hi)//2
        if predicate(mid):
            hi=mid
        else:
            lo=mid+1
    return lo


class Profile:
    def __init__(self,N):
        check(type(N) is int and N>=4,"need N at least four")
        self.N=N
        self.visits=self.queries=self.integers=0
        # prefix[t] sums the coefficients with indices 0,...,t-1.
        self.prefix=[0]
        term=1
        for i in range(N-1):
            self.prefix.append(self.prefix[-1]+term)
            term=term*(N-2-i)//(i+1)
        self.total=self.prefix[-1]
        check(self.total==1<<(N-2),"binomial sum")
        self.prefix.extend((self.total,self.total))
        self.all=self.stats(2,N)

    def stats(self,left,right):
        if left>right:
            return 0,0,0
        p=self.prefix
        D=p[right-1]-p[left-2]
        A=p[right]-p[left-1]
        B=(self.N-2)*A-(p[right+1]-p[left])
        return D,A,B

    def valley(self,v,C):
        # The weighted median keys are (root_i, -i), the order
        # immediately to the right of v. Find the unique smallest key.
        slope=-C-self.N*v
        return self.N if slope<=0 else min(self.N,2+(2*C)//slope)

    def level(self,v,C,j):
        return F((self.N-j)*(C*j+(self.N-1)*(j-1)*v),j*(j-1))

    def interval(self,v,C,j):
        # Solve root_i <= root_j, breaking ties by decreasing i.
        a=-C*j-self.N*(j-1)*v
        if a<=0:
            return j,self.N
        r=min(self.N,1+C*j//a)
        return (r+1,j) if r<j else (j,r)

    def median(self,v,C):
        N=self.N
        m=self.valley(v,C)
        def enough(i):
            self.queries+=1
            lo,hi=self.interval(v,C,i)
            return 2*(self.prefix[hi-1]-self.prefix[lo-2])>=self.total
        left=m-first_true(0,m-2,lambda j:enough(m-j))
        right=first_true(m+1,N,enough)
        pool=[j for j in (left,right) if 2<=j<=N]
        check(pool,"missing median")
        return min(pool,key=lambda j:(self.level(v,C,j),-j))

    def signed_sums(self,l,r):
        return tuple(2*a-b for a,b in zip(self.stats(l,r),self.all))

    def real_row(self,v,C=1):
        """Value, selected median and right derivative of the profile."""
        self.visits+=1
        j=self.median(v,C)
        w=self.level(v,C,j)
        d,a,b=self.signed_sums(*self.interval(v,C,j))
        value=abs(v)+d*w-a*C-b*v
        slope=(1 if v>=0 else -1)+d*F((self.N-1)*(self.N-j),j)-b
        return value,w,slope

    def cost(self,v,w,C):
        """Exact cost of any integer or rational pair, without expanding the filter."""
        self.integers+=1
        m=self.valley(v,C)
        def above(i):
            self.queries+=1
            return self.level(v,C,i)>w
        lo=first_true(2,m,lambda i:not above(i))
        hi=first_true(m+1,self.N,above)-1
        d,a,b=self.signed_sums(lo,hi)
        return abs(v)+d*w-a*C-b*v

    def optimum(self):
        # All kinks are zero or -ij/[N(i-1)(j-1)], with bounded
        # denominator. Isolate one kink by the right derivative.
        limit=self.N**3
        lo,hi=F(-2),F(1)
        while (hi-lo)*limit**2>=1:
            mid=(lo+hi)/2
            if self.real_row(mid)[-1]<0:
                lo=mid
            else:
                hi=mid
        v=((lo+hi)/2).limit_denominator(limit)
        check(lo<v<=hi,"failed to isolate optimizer")
        best,w,slope=self.real_row(v)
        check(slope>=0 and self.real_row(lo)[-1]<0,"incorrect derivative bracket")
        return best,v,w

    def at_gain(self,origin,cap,C):
        # The continuous partial minimum is convex. Once outside the
        # budget the rest of the same outward ray is impossible.
        start=(C*origin).__floor__()
        for v,direction in ((start,-1),(start+1,1)):
            while True:
                val,w,_=self.real_row(v,C)
                if val>C*cap:
                    break
                lower=w.__floor__()
                for z in (lower,lower+1):
                    if self.cost(v,z,C)<=C*cap:
                        return v,z
                v+=direction
        return None

    def solve(self):
        norm,origin,companion=self.optimum()
        cap=norm*F(101,100)
        bits=0
        while True:
            pair=self.at_gain(origin,cap,1<<bits)
            if pair is not None:
                break
            bits+=1
        return dict(width=self.N,bits=bits,real=[str(origin),str(companion)],
                    integer=list(pair)),dict(rows=self.visits,queries=self.queries,integers=self.integers)


def expand(N,C,v,w):
    """Observed numerator in site order 0,2,...,N. Supports rational checks."""
    out=[]
    a=b=0
    t=1
    for i in range(N+1):
        x=(-1)**i*(v*t-(C+(N-2)*v)*b+w*a)
        if i==1:
            check(x==C,"wrong missing coefficient")
        else:
            out.append(-x)
        a,b=b,t
        t=t*(N-2-i)//(i+1)
    return out


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--width",type=int,required=True)
    arg.add_argument("--out",type=Path)
    arg.add_argument("--expand",action="store_true",help="also print all integer weights")
    opts=arg.parse_args()
    answer,work=Profile(opts.width).solve()
    if opts.out:
        save(opts.out,answer)
    display=dict(certificate=answer,work=work)
    if opts.expand:
        row=expand(opts.width,1<<answer["bits"],*answer["integer"])
        display["numerator_hex"]=[hex(x) for x in row]
    print(json.dumps(display))
