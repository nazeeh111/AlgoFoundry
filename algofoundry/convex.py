"""Compile scalar measurements into sharp bounds for a missing convex value.

Each sensor returns the average of two values. Equal locations denote
a direct observation. A bound is one signed row on these averages and
the unobserved target. No limits on the slopes or heights are assumed.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import gcd
from itertools import product


def require(test,message):
    if not test:
        raise ValueError(message)


def primitive(v):
    scale=gcd(*v)
    require(scale!=0,"zero relation")
    return tuple(x//scale for x in v)


def remove(row,pivot,j):
    """Eliminate column j by subtracting a multiple of pivot.

    The coefficient on row is always positive. In the inequality
    phase the signs in column j are opposite, so both are positive.
    """
    unit=1 if pivot[j]>0 else -1
    return primitive(tuple(unit*(a*pivot[j]-b*row[j]) for a,b in zip(row,pivot,strict=True)))


def supports(rays,j):
    """Eliminate one hidden coordinate in the cone of positive proofs.

    Key masks record the adjacent convexity inequalities used. Dependence
    on a proper submask prevents a proof from generating an extreme ray.
    """
    pos,neg=[],[]
    pool={}
    for key,row in rays.items():
        if row[j]==0:
            pool[key]=row
        elif row[j]>0:
            pos.append((key,row))
        else:
            neg.append((key,row))
    for (a,r),(b,s) in product(pos,neg):
        if a|b not in pool:
            pool[a|b]=remove(r,s,j)
    minimal={}
    for k in sorted(pool,key=lambda u:(u.bit_count(),u)):
        if not any(q&k==q for q in minimal):
            minimal[k]=pool[k]
    return minimal


@dataclass(frozen=True)
class Relation:
    # coefficients times (observations, target) have nonnegative sum
    coefficients: tuple[int,...]
    # The same expression up to positive scale, as adjacent slope changes.
    proof: tuple[int,...]

    @property
    def side(self):
        return (self.coefficients[-1]>0)-(self.coefficients[-1]<0)

    def value(self,observations):
        c=self.coefficients
        v=sum(x*y for x,y in zip(c[:-1],observations,strict=True))
        if not c[-1]:
            require(v>=0,"inconsistent measurements")
            return None
        return Fraction(-v,c[-1])


@dataclass(frozen=True)
class Program:
    # Knots are integers in any common unit specified by the observer.
    probes: tuple[tuple[int,int],...]
    target: int
    sites: tuple[int,...]
    relations: tuple[Relation,...]
    sizes: tuple[int,...]

    def interval(self,observations):
        """Check the observed domain and return the full attainable interval."""
        lo=hi=None
        for r in self.relations:
            v=r.value(observations)
            if r.side>0:
                lo=v if lo is None else max(v,lo)
            if r.side<0:
                hi=v if hi is None else min(v,hi)
        require(lo is None or hi is None or lo<=hi,"inconsistent measurements")
        return lo,hi

    def bounds(self):
        return tuple(r.coefficients for r in self.relations if r.side)


def compile_bounds(probes,target):
    """Enumerate the irredundant projected inequalities by exact elimination.

    The measured linear forms and target evaluation must be independent.
    Averages count twice so that all discovery operations stay integral.
    Intermediate cones can have exponentially many extreme rays.
    """
    probes=tuple(tuple(p) for p in probes)
    require(type(target) is int and all(len(p)==2 and all(type(x) is int for x in p)
            for p in probes),"expected integer positions in common units")
    sites=tuple(sorted({x for p in probes for x in p}|{target}))
    n,m=len(sites),len(probes)
    require(n>=3 and m>=1,"insufficient geometry")
    index={x:i for i,x in enumerate(sites)}
    # Columns represent the values at all sites, all probe outputs,
    # the target value and the coefficients of the proof respectively.
    width=n+m+1+n-2
    equations=[]
    for i,(a,b) in enumerate((*probes,(target,target))):
        row=[0]*width
        row[index[a]]+=1
        row[index[b]]+=1
        row[n+i]=-2
        equations.append(tuple(row))
    slopes=[]
    for j,(a,b,c) in enumerate(zip(sites,sites[1:],sites[2:])):
        row=[0]*width
        d=gcd(c-b,b-a)
        row[j:j+3]=[(c-b)//d,-(c-a)//d,(b-a)//d]
        row[n+m+1+j]=1
        slopes.append(tuple(row))
    for j in range(n):
        pivot=next((v for v in equations if v[j]),None)
        if pivot is None:
            continue
        equations.remove(pivot)
        equations=[remove(r,pivot,j) for r in equations]
        slopes=[remove(r,pivot,j) for r in slopes]
    require(not equations,"redundant measurement or observed target")
    rays={1<<i:r for i,r in enumerate(slopes)}
    sizes=[len(rays)]
    while True:
        live=[j for j in range(n) if any(r[j] for r in rays.values())]
        if not live:
            break
        def cost(j):
            return sum(v[j]>0 for v in rays.values())*sum(v[j]<0 for v in rays.values())
        j=min(live,key=cost)
        rays=supports(rays,j)
        sizes.append(len(rays))
    result=[]
    for r in rays.values():
        coeff=primitive(r[n:n+m+1])
        proof=primitive(r[n+m+1:])
        require(min(proof)>=0 and sum(coeff)==0,"invalid convexity proof")
        result.append(Relation(coeff,proof))
    result.sort(key=lambda r:r.coefficients)
    return Program(probes,target,sites,tuple(result),tuple(sizes))


# These are the locations of the existing unrounded forecasts at the
# final binary split, including the projections with a 0.66 noise floor.
# The locations use units of 1/100 of the final displacement.
SENSORS=((0,0),(-50,-50),(50,50),(75,75),(-25,25),(-75,75),(-100,100),
         (-125,125),(-150,150),(-200,200),(-41,91),(9,141))
SMALL=(1,2,3,5,6)


def readings(z,d,w,positions=SENSORS):
    """For F(t)=sum_i w_i |z_i+t*d_i|, return 100 times each probe.

    Only compute folded absolute values of fractional states and radii.
    No integral response or endpoint cost is evaluated. The observer
    must separately supply the units of z and d.
    """
    items=tuple(zip(z,d,w,strict=True))
    require(items and all(type(a) is type(b) is type(c) is int and c>0
                          for a,b,c in items),"positive integer weights required")
    result=[]
    for a,b in positions:
        require((a+b)%2==0 and (a+b)!=200,"no direct endpoint")
        center=(a+b)//2
        radius=abs(a-b)//2
        result.append(sum(q*max(abs(100*x+center*y),radius*abs(y)) for x,y,q in items))
    return tuple(result)
