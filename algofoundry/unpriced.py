"""Fit proof rules from measurements only, without terminal prices.

The input is a list of Input vectors. There is no problem identifier or
price callback. Context selection is an external experimental variable.
"""
from fractions import Fraction as F
from itertools import combinations

from .blend import Blend,inner,max_cover,normalized
from .convex import primitive,require
from .screen import Gate,canonical


def separate(contexts):
    """Determine which side, if any, has a proof. No target supervision."""
    result={}
    for side in (1,-1):
        forms=normalized(side)
        gains={}
        for j,x in enumerate(contexts):
            boundary=x.unit*(x.limit+int(side<0))
            v=(*x.values,boundary)
            g=tuple(-inner(r,v) for r in forms)
            if max(g)>0:
                gains[j]=primitive(g)
        result[side]=gains
    require(not result[1].keys()&result[-1].keys(),"measurement implies conflicting decisions")
    return result


def unpriced_blend(contexts):
    groups=separate(contexts)
    fits=[]
    logs=[]
    for s in (1,-1):
        w,report=max_cover(len(normalized(s)),groups[s])
        fits.append(w)
        logs.append(report)
    blind=len(contexts)-sum(map(len,groups.values()))
    return Blend(tuple(fits)),dict(unresolved=blind+sum(t["unresolved"] for t in logs),
                        ambiguous=blind,sides=logs)


def table(contexts):
    """Minimize width relative to the acceptance threshold, after coverage."""
    require(len(contexts)>0,"empty fit")
    report={}
    for row in canonical():
        bound=[]
        hits=0
        for j,x in enumerate(contexts):
            a=row[-1]
            # Signed contribution to U-L, up to a cancelling translation.
            # Incorrect prices are never supplied as fictitious targets.
            offset=inner(row[:-1],x.values)+a*x.unit*x.limit
            if offset+min(0,a)*x.unit<0:
                hits|=1<<j
            bound.append(round(F(10**6*offset,abs(a)*max(1,x.limit)*x.unit)))
        report[row]=hits,bound
    return report


def unpriced_gate(entries,width):
    require(entries and type(width) is int and 1<=width<=6,"fit size")
    def union(rows):
        q=0
        for r in rows:
            q|=entries[r][0]
        return q
    def objective(rows):
        span=sum(min(v) for v in zip(*(entries[k][1] for k in rows),strict=True))
        return (-union(rows).bit_count(),span,sum(u!=0 for r in rows for u in r),rows)
    selected=[]
    for s in (1,-1):
        relevant=[r for r in entries if r[-1]*s>0]
        selected.extend(min(combinations(relevant,width),key=objective))
    kept=[]
    while selected:
        choice=min(selected,key=lambda k:(-union(kept+[k]).bit_count(),k))
        kept.append(choice)
        selected.remove(choice)
    size=len(next(iter(entries.values()))[1])
    return Gate(tuple(kept)),size-union(kept).bit_count()
