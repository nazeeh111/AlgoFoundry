"""Input generators for the graph and fixed-gain differentiation panels."""
from dataclasses import dataclass
from math import comb, factorial, prod
from .scan import check
from .scan_bound import basis, tests
from .scan_search import derive

ORDERS=tuple(range(15,21))
DERIVATIVES=(5,8,11,14,17)
BOUND=2_500_000


@dataclass(frozen=True)
class Task:
    family:str
    k:int
    r:int
    mass:int
    gain:int=0

    @property
    def key(self):
        return f"{self.family}-{self.k:02}-{self.r:02}-{self.gain}"

    @property
    def graph(self):
        return self.family=="graph"


def steps(total,count,start=1):
    if count==0:
        if total==0:
            yield ()
        return
    for first in range(start,total//count+1):
        for rest in steps(total-first,count-1,first):
            yield (first,)+rest


def polynomial(parts):
    x=[1]
    for b in parts:
        x=[i-j for i,j in zip(x+[0]*b,[0]*b+x)]
    return x


def ceiling(k):
    return min(derive(polynomial(p),k)["cost"]
               for r in range(k,k+7) for p in steps(r,k))


def standard(k,a):
    # (1-z)^k (1+z)^a. Trailing zeros are free.
    x=[(-1)**j*comb(k,j) for j in range(k+1)]
    for _ in range(a):
        x=[i+j for i,j in zip(x+[0],[0]+x)]
    return x


def envelope(mass,k,r):
    # Product of interval lengths rounded up independently of the offset.
    return prod(1+(2*mass*r**j)//(2**(k+1+max(0,2*j-1))*factorial(j))
                for j in range(r-k))


def panel():
    for k in ORDERS:
        cap=ceiling(k)
        for r in range(k,k+7):
            yield Task("graph",k,r,cap-2*r)
    for k in DERIVATIVES:
        for a in (1,2,3):
            mass=sum(map(abs,standard(k,a)))
            for r in range(k+4,k+8):
                if envelope(mass,k,r)<=BOUND:
                    yield Task("stencil",k,r,mass,2**a)


def chart(task):
    """Return [moments, coefficients, lead] for offset and integral columns.

    For a stencil all columns admit an additional factor (1-z).
    Multiplication by (1+z)^j gives j initial alternating zero moments.
    This yields a triangular basis directly, with no lattice rounding.
    """
    k,r=task.k,task.r
    if task.graph:
        cols=basis(k,r)
        n=len(cols)
        return [0]*(n+r+2),[x[:n+r+2] for x in cols]
    check(task.family=="stencil" and task.gain>0 and k<r,"stencil domain")
    n=r-k
    rows=tests(n-1,r)
    def record(x,lead):
        x=x+[0]*(r+1-len(x))
        return [sum(a*b for a,b in zip(row,x)) for row in rows]+x+[lead]
    offset=record([task.gain*c for c in standard(k,0)],task.gain)
    columns=[]
    for j in range(n):
        # (-1)^j (1-z)^(k+1)(1+z)^j
        v=record([(-1)**j*c for c in standard(k+1,j)],0)
        check(not any(v[:j]) and v[j]==2**(k+1+max(0,2*j-1))*factorial(j),
              "incorrect stencil chart diagonal")
        columns.append(v)
    return offset,columns
