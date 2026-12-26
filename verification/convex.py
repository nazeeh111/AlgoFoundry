"""Independent proof checker for sharp convex bounds on averaged samples.

The checker accepts a program as an input document. It reconstructs the
unobserved degrees of freedom as signed components of a graph. It never
runs the program synthesis or trusts a numerical tolerance.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from math import gcd
from pathlib import Path
import json

SENSORS=((0,0),(-50,-50),(50,50),(75,75),(-25,25),(-75,75),(-100,100),
         (-125,125),(-150,150),(-200,200),(-41,91),(9,141))


def check(ok,message):
    if not ok:
        raise ValueError(message)


def reduce_int(w):
    d=gcd(*w)
    check(d!=0,"zero coefficient row")
    return tuple(v//d for v in w)


def dependencies(positions,sensors,target):
    # Zero readings set a vertex to zero on a loop. Across a non-loop
    # edge its value is the negative of its neighbor's. An odd cycle
    # forces the entire component to vanish.
    links={x:set() for x in positions}
    for a,b in (*sensors,(target,target)):
        links[a].add(b)
        links[b].add(a)
    remaining=set(positions)
    while remaining:
        node=min(remaining)
        sign={node:1}
        stack=[node]
        forced=False
        while stack:
            a=stack.pop()
            remaining.discard(a)
            for b in links[a]:
                if b in sign:
                    forced|=sign[b]==sign[a]
                else:
                    sign[b]=-sign[a]
                    stack.append(b)
        if not forced:
            yield tuple(sign.get(s,0) for s in positions)


def curvature(sites):
    for j in range(len(sites)-2):
        u=sites[j+1]-sites[j]
        v=sites[j+2]-sites[j+1]
        row=[0]*len(sites)
        row[j:j+3]=[v,-(u+v),u]
        yield reduce_int(row)


def signed_circuit(B,ids):
    """Test rank and the sign of the single possible dependence."""
    vectors=[]
    for k,i in enumerate(ids):
        # The subset must become dependent for the first time at
        # the last row. Keep track of all elimination coefficients.
        row=(*B[i],*(int(k==j) for j in range(len(ids))))
        for col,pivot in vectors:
            if row[col]:
                row=reduce_int([x*pivot[col]-y*row[col] for x,y in zip(row,pivot,strict=True)])
        u=next((j for j in range(len(B[i])) if row[j]),None)
        if u is None:
            if k+1!=len(ids):
                return None
            v=row[-len(ids):]
            if min(v)>0 or max(v)<0:
                coeff=[0]*len(B)
                for j,y in zip(ids,v,strict=True):
                    coeff[j]=abs(y)
                return reduce_int(coeff)
            return None
        vectors.append((u,row))
    return None


def circuits(axes,rows):
    B=[tuple(sum(v*y for v,y in zip(row,a,strict=True)) for a in axes) for row in rows]
    # A zero row already supplies a singleton. It cannot occur in
    # a minimal dependence with any other row.
    nonzero=[i for i,b in enumerate(B) if any(b)]
    for s in range(1,len(axes)+2):
        for ids in combinations(nonzero if s>1 else range(len(B)),s):
            z=signed_circuit(B,ids)
            if z:
                yield z


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def find_witness(rows,sites,proof):
    # Prescribe curvature zero on exactly this support. Start with
    # two zero heights and recover all others by a recurrence.
    y=[F(0),F(0)]
    for i,r in enumerate(rows):
        y.append((int(not proof[i])-dot(r[:i+2],y))/r[i+2])
    return dict(zip(sites,y,strict=True))


def check_program(doc,*,strict=True):
    probes=tuple(tuple(o) for o in doc["probes"])
    point=doc["target"]
    check(all(len(o)==2 and all(type(z) is int for z in o) for o in probes)
          and type(point) is int,"invalid positions")
    if strict:
        check(point==100 and probes==SENSORS,"different experiment")
    sites=sorted({v for pair in probes for v in pair}|{point})
    check(list(doc["sites"])==sites,"missing knot")
    axes=list(dependencies(sites,probes,point))
    check(len(axes)+len(probes)+1==len(sites),"measurement dependence")
    rows=list(curvature(sites))
    proofs=set(circuits(axes,rows))
    observed=set()
    forms=[]
    count=Counter()
    pairs=(*probes,(point,point))
    for item in doc["relations"]:
        a,b=(tuple(item[k]) for k in ("coefficients","proof"))
        check(len(a)==len(pairs) and len(b)==len(rows) and
              all(type(x) is int for x in a+b),"wrong row shape")
        check(a==reduce_int(a) and b in proofs and b not in observed,"invalid or repeated support")
        observed.add(b)
        # Prove the inequality on every convex function, including
        # the linear part, by coefficient comparison at every site.
        left=tuple(sum(k*pair.count(z) for k,pair in zip(a,pairs,strict=True)) for z in sites)
        right=tuple(dot(b,column) for column in zip(*rows,strict=True))
        check(reduce_int(left)==reduce_int(right),"proof does not imply this inequality")
        count["lower" if a[-1]>0 else "upper" if a[-1]<0 else "consistency"]+=1
        forms.append(a)
    check(proofs==observed,"not all sharp inequalities were recovered")
    for item,form in zip(doc["relations"],forms,strict=True):
        y=find_witness(rows,sites,item["proof"])
        point_values=[(y[u]+y[v])/2 for u,v in pairs]
        for a in forms:
            slack=dot(a,point_values)
            check(slack==0 if a==form else slack>0,"missing strict facet witness")
    return dict(knots=len(sites),hidden=len(axes),generators=len(proofs),**count)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("program",type=Path)
    args=p.parse_args()
    print(check_program(json.loads(args.program.read_bytes())))
