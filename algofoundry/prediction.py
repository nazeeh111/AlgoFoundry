"""Two families of exact sensor predictions outside the polynomial line."""
from dataclasses import dataclass
from functools import cached_property
from fractions import Fraction as F
from math import comb
from .round_space import choose_basis,mul
from .scan import check


def inverse(matrix):
    n=len(matrix)
    a=[[*map(F,row),*(F(i==j) for j in range(n))] for i,row in enumerate(matrix)]
    for j in range(n):
        p=next(i for i in range(j,n) if a[i][j])
        a[j],a[p]=a[p],a[j]
        v=a[j][j]
        a[j]=[z/v for z in a[j]]
        for i in range(n):
            if i!=j and a[i][j]:
                m=a[i][j]
                a[i]=[x-m*y for x,y in zip(a[i],a[j])]
    check(all(x.denominator==1 for row in a for x in row[n:]),"nonintegral coordinate transform")
    return tuple(tuple(int(v) for v in r[n:]) for r in a)


def simplex(degree):
    return tuple((i,t-i) for t in range(degree+1) for i in range(t+1))


def boundary(sites):
    known=set(sites)
    candidates={(i+u,j+v) for i,j in sites for u,v in ((1,0),(0,1))}
    return sorted((i,j) for i,j in candidates-known
                  if (not i or (i-1,j) in known) and (not j or (i,j-1) in known))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


@dataclass(frozen=True)
class Prediction:
    family:str
    degree:int
    size:int
    lag:int=1
    period:int=0
    drift:int=0
    extras:tuple=()
    noise:tuple=()
    tolerance:str="1/100"

    def __post_init__(self):
        check(all(type(x) is int and x>=1 for x in (self.degree,self.size,self.lag))
              and F(self.tolerance)>0,"dimensions")
        if self.family=="surface":
            check(len(self.extras)==self.size and not self.period and not self.drift,"surface grid")
            points=simplex(self.degree)
            for p in self.extras:
                check(p in boundary(points),"grid is not closed under coordinate decrease")
                points+=p,
        else:
            check(self.family=="cycle" and self.period in (2,3) and 0<=self.drift<=self.degree
                  and not self.extras,"oscillation specification")
        check(not self.noise or (len(self.noise)==self.n+1 and all(type(x) is int and x>=1
              for x in self.noise)),"reading error bounds")

    @classmethod
    def parse(cls,d):
        return cls(**dict(d,noise=tuple(d["noise"]),extras=tuple(map(tuple,d["extras"]))))

    @property
    def rank(self):
        return (comb(self.degree+2,2) if self.family=="surface" else
                self.degree+1+(self.period-1)*(self.drift+1))

    @property
    def n(self):
        return self.rank+self.size-1

    @cached_property
    def weights(self):
        return self.noise or (1,)*(self.n+1)

    @cached_property
    def sites(self):
        if self.family=="surface":
            return simplex(self.degree)+self.extras
        return tuple(range(self.n+1))

    @cached_property
    def goal(self):
        return (-self.lag,-1) if self.family=="surface" else -self.lag

    @cached_property
    def responses(self):
        if self.family=="surface":
            def row(p):
                return [p[0]**i*p[1]**j for i,j in simplex(self.degree)]
        else:
            def row(p):
                z=[p**i for i in range(self.degree+1)]
                for j in range(1,self.period):
                    for i in range(self.drift+1):
                        z.append(p**i*int(p%self.period==j))
                return z
        desired=row(self.goal)
        return tuple(zip(zip(*map(row,self.sites)),desired))

    @cached_property
    def difference(self):
        col=(1,)
        for i in range(self.degree+1):
            col=mul(col,(1,-1))
        for i in range(self.drift+1):
            col=mul(col,(1,)*self.period)
        return tuple(col)

    @cached_property
    def base(self):
        if self.family=="cycle":
            # Coefficient D_0 is one. Apply the recurrence backwards.
            last=[tuple(int(i==j) for j in self.sites) for i in range(self.rank)]
            for i in range(self.lag):
                lead=tuple(-dot(row,self.difference[1:]) for row in zip(*last))
                last=[lead]+last[:-1]
            return last[0]
        out=[]
        for i,j in self.sites:
            # Evaluate the bivariate Newton interpolant at (-lag,-1).
            out.append((-1)**(i+j)*sum(comb(self.lag+a-1,a)*comb(a,i)*comb(b,j)
                        for a,b in simplex(self.degree) if a>=i and b>=j))
        return tuple(out)

    @cached_property
    def columns(self):
        if self.family=="cycle":
            return tuple(mul(self.difference,u) for u in choose_basis(self.size))
        return tuple(tuple((-1)**(a+b-i-j)*comb(a,i)*comb(b,j) if i<=a and j<=b else 0
                           for i,j in self.sites) for a,b in self.extras)

    @cached_property
    def reverse(self):
        return inverse(list(zip(*self.columns))[self.rank:])

    def norm(self,x):
        return dot(map(abs,x),self.weights)

    def construct(self,v,C):
        return tuple(x*C+dot(row,v) for x,row in zip(self.base,zip(*self.columns)))

    def coordinates(self,x,C):
        rem=[a-C*b for a,b in zip(x[self.rank:],self.base[self.rank:])]
        return tuple(dot(row,rem) for row in self.reverse)

    def test(self,x,C):
        check(type(C) is int and C>0 and all(type(t) is int for t in x),"integer signal")
        check(all(dot(row,x)==C*b for row,b in self.responses),"wrong response")
        return self.norm(x)
