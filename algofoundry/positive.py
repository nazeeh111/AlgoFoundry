"""Exact one- and two-read decisions for nonnegative convex curves.

Use all affine pieces of oriented hinges. The target coordinate is
the last component of every vector, measured at t=1. The observation
box and integer cost permit strict comparisons after preprocessing.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import ceil
from .convex import primitive,require
from .dispatch import ERROR
from .readout import SITES,COUNT,Q,probes


def axes():
    def integral(fn):
        return primitive(tuple(int(2*z) for z in probes(fn)))
    data={integral(lambda t:1)}
    for x in SITES:
        for u in (-1,1):
            row=tuple(int(2*z) for z in probes(lambda t:max(0,u*(t-x))))
            if any(row):
                data.add(primitive(row))
    return tuple(sorted(data))


def cross(x,y):
    return tuple(x[i-2]*y[i-1]-x[i-1]*y[i-2] for i in range(3))


def pair(data,i,j):
    """Extreme rays of the polar cone subdivided by reading signs."""
    rays={(r[i],r[j],r[-1]) for r in data}
    cuts={(1,0,0),(0,1,0)}
    for u,v in combinations(sorted(rays|cuts),2):
        normal=cross(u,v)
        if not normal[-1]:
            continue
        a,b,c=primitive(normal)
        for k in (-1,1):
            if all(k*(a*x+b*y+c*z)>=0 for x,y,z in rays):
                row=[0]*(COUNT+1)
                row[i],row[j],row[-1]=k*a,k*b,k*c
                yield tuple(row)


@lru_cache(maxsize=1)
def rules():
    projections=axes()
    programs=set()
    for i,j in combinations(range(COUNT),2):
        programs.update(pair(projections,i,j))
    return tuple(sorted(programs,key=lambda w:(sum(map(bool,w)),w)))


def caps(mu,budget,forms=None,error=ERROR):
    forms=rules() if forms is None else forms
    require(type(error) is int and error>=0 and budget>0,"observation contract")
    k=(mu+budget).__floor__()
    borders=[Q*F(k+j-mu,budget) for j in (0,1)]
    return tuple(ceil(-v[-1]*borders[int(v[-1]<0)])-1-error*sum(map(abs,v[:-1]))
                 for v in forms)


@lru_cache(maxsize=1)
def menu():
    """Keep all old tests. Add all useful one- and two-reading certificates."""
    from .readout import catalog,supports
    return tuple(sorted({r for r in rules()+catalog() if any(r[:-1])},
                        key=lambda r:(supports(r).bit_count(),supports(r),r)))


@lru_cache(maxsize=1)
def schema():
    from .readout import supports
    return tuple((supports(v),tuple((j,k) for j,k in enumerate(v[:-1]) if k),v[-1]<0)
                 for v in menu())


@lru_cache(maxsize=None)
def activate(old,i):
    return tuple(t for t,(s,_,_) in enumerate(schema()) if s&old!=s and s&(old|(1<<i))==s)


def run(plan,read,limits):
    """Online interpreter. Stop as soon as an observed proof fires."""
    seen={}
    mask=checked=0
    def order():
        yield from plan.prefix
        if plan.low:
            yield from (plan.low if seen[plan.test]<=plan.cut else plan.high)
    for i in order():
        seen[i]=read(i)
        for j in activate(mask,i):
            checked+=1
            _,row,ok=schema()[j]
            if sum(z*seen[t] for t,z in row)<=limits[j]:
                return ok,len(seen),checked
        mask|=1<<i
    return None,len(seen),checked


def usable(x,limits):
    """For training or retrospective audits. All observations must be paid."""
    signs=set()
    witness=set()
    for (s,row,ok),b in zip(schema(),limits,strict=True):
        if sum(z*x[t] for t,z in row)<=b:
            signs.add(ok)
            witness.add(s)
    require(len(signs)<=1,"contradictory decisions")
    return next(iter(signs),None),tuple(sorted(witness))
