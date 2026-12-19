"""Evaluate the frozen post-paper experiment. No part of fitting imports this."""
import argparse
from collections import Counter
from functools import lru_cache
from fractions import Fraction
import hashlib
import json
from math import factorial
from pathlib import Path

from .grow import materialize,relation,measure,task,write
from .cactus_compiler import squares,emit
from .matrix import validate
from verification.basis import comparisons,conflict,check
from verification.structures import independent


def read(src):
    freeze=json.loads((src/"freeze.json").read_bytes())
    out={}
    for name,d in freeze.items():
        raw=(src/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=d:
            raise ValueError("trajectory changed")
        out[name.split(".")[0]]=json.loads(raw)
    return out


def score(h,d,s,external):
    a,b,c,e=h["coefficients"]
    rule=h["program"]
    if rule.get("degree")==d:
        m=dict(zip(("one","degree","crossings","outside"),external))
        test=relation(m[rule["left"]],m[rule["right"]],rule["relation"])
    else:
        test=0
    return d*a+b*s+int(test)*(c*d+e*s)


def field(h,g):
    out=[]
    r=h["program"].get("rounds")
    for u,a in enumerate(g):
        d=len(a)
        row=(1,d,0,0)
        if d==h["program"].get("degree"):
            row,_=measure(g,u,None if r=="until_stable" else r)
        out.append(score(h,d,sum(len(g[j]) for j in a),row))
    return out


def project(h,x):
    ds=list(map(int,x.rstrip("*")))
    # A nontrivial component of equal-degree-two vertices is a path.
    # Exactly two edges leave it. The ends coincide at one external
    # vertex just for an end cycle. Singletons also have two exits.
    return score(h,len(ds),sum(ds),(1,len(ds),2,1 if x.endswith("*") else 2))


@lru_cache(maxsize=64)
def forced(adjacency):
    return independent([set(ns) for ns in adjacency])


def check_failed(h,graph,root=None):
    scores=field(h,graph)
    best,values=forced(tuple(tuple(sorted(v)) for v in graph))
    if root is None:
        root=next(i for i,x in enumerate(scores) if x==max(scores) and values[i]<best)
    if scores[root]!=max(scores) or values[root]>=best:
        raise ValueError("invalid refutation")
    return dict(root=root,best=best,forced=values[root])


def certify(h,examples,basis):
    rule=h["program"]
    r=rule.get("rounds",0)
    if r!="until_stable" or rule.get("degree")!=2:
        k=r+1 if r!="until_stable" else 1
        graph=examples[k]
        witness=check_failed(h,graph)
        return dict(exact=False,k=k,**witness)
    least,g,s=min((project(h,g)-project(h,s),g,s) for g,s in comparisons())
    if least>0:
        return dict(exact=True,margin=least)
    example=basis[g,s]
    tiles,graph=conflict(example["rows"])
    root=tiles.index({(0,0),(1,0),(0,1),(1,1)})
    return dict(exact=False,guard=g,rival=s,**check_failed(h,graph,root))


def schedule(h,g):
    live=list(range(len(g)))
    chosen=[]
    while live:
        z=field(h,g)
        i=z.index(max(z))
        chosen.append(live[i])
        alive=[j for j in range(len(live)) if j!=i and j not in g[i]]
        index={v:k for k,v in enumerate(alive)}
        g=[{index[v] for v in g[j] if v in index} for j in alive]
        live=[live[j] for j in alive]
    return chosen


def uniform(first,weights):
    """Count all 9! permutations by subsets, stopping at the first hit."""
    n=len(weights)
    ways=[0]*(1<<n)
    ways[0]=1
    hits=Counter()
    labels=0
    for mask,prefix in enumerate(ways):
        depth=mask.bit_count()
        if first[mask]:
            multiplicity=prefix*factorial(n-depth)
            hits[depth]+=multiplicity
            labels+=multiplicity*sum(w for i,w in enumerate(weights) if mask>>i&1)
        else:
            for i in range(n):
                if not mask>>i&1:
                    ways[mask|1<<i]+=prefix
    missed=0 if first[-1] else ways[-1]
    if sum(hits.values())+missed!=factorial(n):
        raise ValueError("permutation counts")
    total=sum(hits.values())
    return dict(permutations=factorial(n),misses=missed,first=dict(sorted(hits.items())),
                queries=str(Fraction(sum(i*c for i,c in hits.items()),total)) if total else None,
                labels=str(Fraction(labels,total)) if total else None)


def experiment(src,out):
    d=read(src)
    out.mkdir(parents=True,exist_ok=True)
    basis=json.loads(Path("results/basis/cases.json").read_text())
    check(basis)
    basis={(row["guard"],row["rival"]):row for row in basis}
    graphs={k:squares(task(3,k))[1] for k in (1,2,3,5,9)}
    ids=d["source"]["initial_ids"]
    bad=d["profiles"]["wrong"]
    certs={i:certify(materialize(i),graphs,basis) for i in ids}
    write(out/"certificates.json",certs)
    subsets=[]
    for mask,(winner,n) in enumerate(d["subsets"]):
        living=[i for i,b in zip(ids,bad,strict=True) if not b&mask]
        if living[0]!=winner or len(living)!=n:
            raise ValueError("wrong saved fit")
        safe=sum(certs[i]["exact"] for i in living)
        subsets.append(dict(size=n,exact=safe,selected_exact=certs[winner]["exact"],winner=winner))
    w=[r["choices"] for r in d["pool"]]
    report={"base":subsets[0],"final":subsets[-1],"uniform":uniform(
        [s["selected_exact"] for s in subsets],w),"methods":{}}
    print("base",subsets[0],"final",subsets[-1],"uniform",report["uniform"],flush=True)
    for name,rows in dict(active=d["active"],**d["comparators"]).items():
        mask=labels=0
        path=[]
        for step,row in enumerate(rows,1):
            i=row["k"]-1
            mask|=1<<i
            labels+=w[i]
            q=subsets[mask]
            if row["selected"]!=materialize(q["winner"]) or row["remaining"]!=q["size"]:
                raise ValueError("checkpoint disagreement")
            path.append(dict(step=step,k=i+1,labels=labels,**q))
        first=next((t for t in path if t["selected_exact"]),None)
        report["methods"][name]=dict(path=path,hit=first)
        print(name,first,flush=True)
    models={"base":materialize(ids[0]),"one":d["active"][0]["selected"],"full":d["selected"]}
    test=[]
    for k in range(10,17):
        t=task(4,k)
        tiles,g=squares(t)
        if len(g)!=5+16*k or max(map(len,g))!=4:
            raise ValueError("wrong test topology")
        programs={}
        for name,h in models.items():
            picks=schedule(h,g)
            p=emit(t,tiles,picks)
            validate(t,p)
            if len(picks)>8*k+1 or (certs[h["id"]]["exact"] and len(picks)!=8*k+1):
                raise ValueError("inconsistent analytical optimum")
            programs[name]=dict(program=p,selections=picks)
        test.append(dict(k=k,problem=vars(t),optimum=t.direct-8*k-1,solutions=programs))
        print("four",k,t.direct,t.direct-8*k-1,[len(v["program"]["ops"]) for v in programs.values()],flush=True)
    write(out/"four.json",test)
    write(out/"summary.json",report)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/growth"))
    p.add_argument("--out",type=Path,default=Path("build/grow_test"))
    args=p.parse_args()
    experiment(args.src,args.out)
