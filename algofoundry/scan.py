"""Small recurrent integer programs on finite arrays, with an exact inverse.

The deployed transition has seven signed weights and a scan direction.
Neither target graphs nor box experiments are required for execution.
"""
from itertools import product
from math import gcd
from pathlib import Path
import json


def check(ok,message):
    if not ok:
        raise ValueError(message)


def catalog():
    return sorted(((w,d) for w in product((-1,0,1),repeat=7) for d in (-1,1)),
                  key=lambda code:(sum(map(abs,code[0])),code))


def encode(code):
    w,d=code
    return dict(weights=list(w),direction=d)


def decode(obj):
    w=obj["weights"]
    d=obj["direction"]
    check(len(w)==7 and all(type(i) is int and -1<=i<=1 for i in w)
          and type(d) is int and abs(d)==1,"expected a signed scan program")
    return tuple(w),d


def load(path=Path("model/scan.json")):
    return decode(json.loads(Path(path).read_bytes()))


def step(w,h,x):
    a,b,c,d,e,f,g=w
    return a*h+b*x+c*abs(h)+d*abs(x)+e*abs(h+x)+f*abs(h-x)+g*(h==x)


def run(code,signal,trace=None):
    """Return the first nonzero terminal index, or None at exhaustion."""
    w,d=code
    s=tuple(signal)[::d]
    for j in range(len(s)):
        h=0
        emitted=[]
        for x in s:
            h=step(w,h,x)
            emitted.append(h)
        if trace is not None:
            trace.append(dict(input=list(s[::d]),emitted=emitted[::d],terminal=h))
        if h:
            return j
        s=emitted[:-1]
    return None


def solve(w,h,y):
    """Invert one site over all integers, rejecting ambiguity.

    The absolute-value features split the line at -h, 0 and h. The
    equality feature is constant on each open interval. An affine
    segment has one preimage or none unless the slope is zero.
    """
    knots=sorted({-h,0,h})
    hits=[p for p in knots if step(w,h,p)==y]
    cuts=[None,*knots,None]
    for lo,hi in zip(cuts,cuts[1:]):
        if lo is not None and hi is not None:
            if hi-lo<=1:
                continue
            if hi-lo==2:
                if step(w,h,lo+1)==y:
                    hits.append(lo+1)
                continue
        q=hi-2 if lo is None else lo+1
        base=step(w,h,q)
        slope=step(w,h,q+1)-base
        if slope==0:
            if base==y:
                return None
            continue
        delta,rem=divmod(y-base,slope)
        x=q+delta
        if rem==0 and (lo is None or lo<x) and (hi is None or x<hi):
            hits.append(x)
    if len(hits)!=1:
        return None
    check(step(w,h,hits[0])==y,"bad inverse")
    return hits[0]


def reverse(code,latent,passes):
    """Prepend zero-output passes. A rejected proposal still costs a trial."""
    w,d=code
    s=tuple(latent)[::d]
    for _ in range(passes):
        h=0
        row=[]
        for y in (*s,0):
            x=solve(w,h,y)
            if x is None:
                return None
            row.append(x)
            h=y
        s=tuple(row)
    return s[::d]


def primitive(signal):
    factor=gcd(*signal)
    if not factor:
        return None
    if next(x for x in signal if x)<0:
        factor=-factor
    return tuple(x//factor for x in signal)
