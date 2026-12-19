"""The learned integer ranker. Reject inputs outside the theorem.

No examples or independent-set solver run at inference.
"""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import json

from .cactus_compiler import squares,schedule,emit
from .core import ROOT
from .matrix import validate
from .specialize import signatures

CONFIG=ROOT/"model/priority.json"


def load_policy(path=CONFIG):
    """Certify the learned coefficients once, prior to any task."""
    obj=json.loads(Path(path).read_bytes())
    if obj["observation"]!="higher-1" or obj["order"]!=["d","s","bd","bs"]:
        raise ValueError("unsupported observation or basis")
    a,b,c,e=obj["coefficients"]
    if any(type(v) is not int for v in (a,b,c,e)):
        raise ValueError("integer coefficients required")
    table={(flag,s):(a+flag*c)*len(s)+(b+flag*e)*sum(s)
           for s in signatures() for flag in [0,1]}
    checked=0
    for sig in signatures():
        if len(sig)<2:
            continue
        for k in [2,3,4]:
            if len(sig)==k or 1 not in sig:
                checked+=1
                if table[0,(k,)]<=table[0,sig]:
                    raise ValueError("failed leaf comparison")
        if 1 not in sig:
            for k in [3,4]:
                checked+=1
                if table[1,(2,k)]<=table[0,sig]:
                    raise ValueError("failed end-cycle comparison")
    for k in [3,4]:
        checked+=1
        if table[1,(2,k)]<=table[1,(2,2)]:
            raise ValueError("failed intracycle comparison")
    if checked!=191:
        raise ValueError("incomplete policy check")
    return table


def scalar_groups(t):
    if t.n!=1 or t.m!=1 or any(y or z for _,_,x,y,z in t.edges):
        raise ValueError("expected a single 1D support")
    positions=sorted(e[2] for e in t.edges)
    previous={}
    faces=[]
    incidence=defaultdict(list)
    for a,b in combinations(positions,2):
        key=a+b
        if key not in previous:
            previous[key]=(a,b)
        elif previous[key] is None:
            raise ValueError("nonlinear scalar pair intersections")
        else:
            face=tuple(sorted((a,b,*previous[key])))
            previous[key]=None
            i=len(faces)
            faces.append(face)
            for x in face:
                incidence[x].append(i)
    graph=[set() for _ in faces]
    for ids in incidence.values():
        if len(ids)>2:
            raise ValueError("tap in more than two groups")
        if len(ids)==2:
            i,j=ids
            if j in graph[i]:
                raise ValueError("two groups share more than one tap")
            graph[i].add(j)
            graph[j].add(i)
    return faces,graph


def scalar_emit(t,faces,chosen):
    remaining={e[2] for e in t.edges}
    ops,terms=[],[]
    for v in chosen:
        a,b,c,d=faces[v]
        if b-a!=d-c or not set(faces[v])<=remaining:
            raise ValueError("not disjoint translated pairs")
        remaining.difference_update(faces[v])
        ops.append([0,0,b-a,0,0])
        terms.extend([(len(ops),a),(len(ops),c)])
    terms.extend((0,x) for x in sorted(remaining))
    while len(terms)>1:
        reduced=[]
        for j in range(0,len(terms)-1,2):
            a,x=terms[j]
            b,y=terms[j+1]
            ops.append([a,b,y-x,0,0])
            reduced.append((len(ops),x))
        if len(terms)%2:
            reduced.append(terms[-1])
        terms=reduced
    root,x=terms[0]
    return dict(task=t.name,inputs=1,ops=ops,out=[[root,x,0,0]])


def synthesize_certified(t,path=CONFIG,audit=False):
    table=load_policy(path)
    scalar=t.n==t.m==1
    faces,g=scalar_groups(t) if scalar else squares(t)
    picked=schedule(g,table=table,audit=audit)
    p=(scalar_emit if scalar else emit)(t,faces,picked)
    validate(t,p)
    if t.direct-len(p["ops"])!=len(picked):
        raise ValueError("savings mismatch")
    return p,dict(choices=faces,conflicts=[sorted(ns) for ns in g],
                  selected=picked,comparisons=191)
