"""Compile sparse proof tests for the rounded observations on a last split.

Use exact rational comparisons for a one-dimensional convex function.
The six symmetric observations are stored as increments above the value
at zero. The remaining six observations are absolute levels.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import lcm
from .convex import SENSORS,require,primitive,compile_bounds

COUNT=len(SENSORS)
TARGET=100
OFFSETS=range(4,10)
SITES=sorted({TARGET,*(k for pair in SENSORS for k in pair)})
Q=10**7


def readings(f):
    return tuple(F(f(a)+f(b),2)-(f(0) if i in OFFSETS else 0)
                 for i,(a,b) in enumerate(SENSORS))


def probes(f):
    return (*readings(f),f(TARGET))


ONE=probes(lambda t:1)
LINE=probes(lambda t:t)
BENDS=tuple(probes(lambda t:max(0,t-v)) for v in SITES[1:-1])


def supports(row):
    return sum(1<<j for j,x in enumerate(row[:-1]) if x)


def check(row):
    """Sufficiency and necessity by the secant slope decomposition."""
    require(len(row)==COUNT+1 and all(type(v) is int for v in row)
            and row[-1] and primitive(row)==tuple(row),"primitive integer form")
    def value(x):
        return sum(a*b for a,b in zip(x,row,strict=True))
    require(not value(ONE) and not value(LINE),"violates an affine curve")
    require(all(value(x)>=0 for x in BENDS),"violates a convex hinge")


def extreme(columns,sign):
    """Every bound on up to three observations is dominated pointwise by
    one of these forms. The best of two endpoints can depend on the input.
    """
    require(1<=len(columns)<=3 and sign in (-1,1),"readout size")
    for i,j in combinations(columns,2):
        d=ONE[i]*LINE[j]-ONE[j]*LINE[i]
        if d:
            break
    else:
        # At most one absolute center. No observation is centered at target.
        return
    k=next((z for z in columns if z!=i and z!=j),None)
    def at(t):
        x=[F(0)]*COUNT
        u,v=F(1),F(TARGET)
        if k is not None:
            x[k]=F(t)
            u-=ONE[k]*t
            v-=LINE[k]*t
        x[i]=(u*LINE[j]-v*ONE[j])/d
        x[j]=(v*ONE[i]-u*LINE[i])/d
        return (*(-sign*w for w in x),F(sign))

    low,high=(F(0),F(0)) if k is None else (None,None)
    left,right=at(0),at(1)
    for test in BENDS:
        a=sum(test[p]*left[p] for p in columns)+test[-1]*sign
        slope=sum(test[p]*(right[p]-left[p]) for p in columns)
        if slope>0:
            low=max(low,-a/slope) if low is not None else -a/slope
        elif slope<0:
            high=min(high,-a/slope) if high is not None else -a/slope
        elif a<0:
            return
    if low is not None and high is not None and low>high:
        return
    for t in (low,high):
        if t is not None:
            row=at(t)
            scale=lcm(*(p.denominator for p in row))
            yield primitive(tuple(int(v*scale) for v in row))
        if low==high:
            break


@lru_cache(maxsize=2)
def sparse(width=3):
    require(width in (2,3),"expected two or three inputs")
    result=sorted({r for count in range(2,width+1)
                  for cols in combinations(range(COUNT),count)
                  for s in (1,-1) for r in extreme(cols,s)})
    for row in result:
        check(row)
    return tuple(result)


def translate(row):
    return (row[0]+sum(row[j] for j in OFFSETS),*row[1:])


@lru_cache(maxsize=1)
def catalog():
    """Retain the full convex envelope even on previously unseen inputs."""
    pure={translate(r) for r in compile_bounds(SENSORS,TARGET).bounds()}
    return tuple(sorted(pure.union(sparse()),key=lambda r:(supports(r).bit_count(),supports(r),r)))
