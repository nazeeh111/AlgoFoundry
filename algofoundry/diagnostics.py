"""Causal probes and counterexamples. Nothing here selects a release."""
from __future__ import annotations
from collections import Counter,defaultdict
import argparse
from itertools import combinations,product
from pathlib import Path
import gzip
import json
import math

import numpy as np

from .evaluation import PRIMARY, read, output, dumps
from .graph import Batch, objective, load, save
from .grid import Grid, sides, neighbors, matching_cover, exact, from_faces
from .specialize import choose, load_table, verified_table, signature, signatures
from .splits import GRID_FAMILIES, grid_panel


def decisions(phase):
    with gzip.open(PRIMARY/f"phase{phase}.jsonl.gz","rt") as f:
        for line in f:
            yield json.loads(line)


def local_types(groups):
    """Recover signatures with exactly the same two-round input computations.

    All incident groups within two steps must have size four. Bond nodes at
    distance one from either the center or its neighboring actions must have
    degree at most two. Distinct graphs can realize the same computation.
    """
    incidence=defaultdict(list)
    for i,group in enumerate(groups):
        for v in group:
            incidence[v].append(i)
    def kind(i):
        if len(groups[i])!=4:
            return None
        shared=[]
        for v in groups[i]:
            others=incidence[v]
            if len(others)>2:
                return None
            if len(others)==2:
                j=others[0]+others[1]-i
                if len(groups[j])!=4:
                    return None
                shared.append(j)
        return shared
    kinds=list(map(kind,range(len(groups))))
    for i,around in enumerate(kinds):
        if around is not None and all(kinds[j] is not None for j in around):
            yield i,tuple(sorted(len(kinds[j]) for j in around))


def counts(root):
    active,supervised,chosen,offered=Counter(),Counter(),Counter(),Counter()
    for phase in range(3):
        for row in decisions(phase):
            ids=set(row["ids"])
            for i,kind in local_types(row["g"]):
                active[kind]+=1
                if len(set(row["costs"]))>1 and i in ids:
                    supervised[kind]+=1
    for family in GRID_FAMILIES:
        for r in read(root/(family+".jsonl.gz")):
            g=Grid(frozenset((tuple(a),tuple(b)) for a,b in r["bonds"]),r["source"])
            faces=g.faces
            adj={p:{q for q in neighbors(p) if q in faces} for p in faces}
            for pick in r["selections"]["101-echo"]:
                p=tuple(pick)
                offered.update(signature(q,adj) for q in adj)
                chosen[signature(p,adj)]+=1
                deleted=adj[p]|{p}
                for v in deleted:
                    for u in adj[v]-deleted:
                        adj[u].remove(v)
                    del adj[v]
    return [dict(signature=k,active=active[k],supervised=supervised[k],
                 offered=offered[k],chosen=chosen[k]) for k in signatures()]


def lessons():
    """Train on a single filter and intervene in both gradient directions."""
    start=load(PRIMARY/"dense.af")
    groups=defaultdict(list)
    for row in decisions(1):
        if len(set(row["costs"]))>1:
            groups[row["task"]].append(row)
    cases=[item for family in GRID_FAMILIES for item in grid_panel(family,16)]
    base=load_table(PRIMARY/"dense.table.json")
    picks=[set(choose(g,base,k)) for _,g,k in cases]
    file=Path("build")/"lesson.af"
    file.parent.mkdir(parents=True,exist_ok=True)
    used=0
    for name,rows in groups.items():
        batch=Batch(rows,beta=1.9)
        loss,grad=objective(start,batch)
        norm=math.sqrt(sum(float((x*x).sum()) for x in grad))
        if norm==0:
            continue
        example={"source":name,"loss":loss,"norm":norm,"states":len(rows)}
        for tag,sign in [("descent",-1),("opposite",1)]:
            w=[p+sign*.1*g/norm for p,g in zip(start,grad)]
            save(w,file)
            table=verified_table(file)
            cases_out=[]
            for (label,g,k),old in zip(cases,picks,strict=True):
                q=choose(g,table,k)
                from_faces(g,q,label,k)
                cases_out.append([label,len(old),len(q),len(old.symmetric_difference(q))])
            example[tag]={"loss":objective(w,batch)[0],"outcomes":cases_out}
        yield example
        used+=1
        if used==32:
            break
    if used!=32:
        raise ValueError("too few nonzero lessons")


def simplest_failure(table):
    """Search in increasing face count on a bounded 4 by 4 conflict grid."""
    sites=list(product(range(4),repeat=2))
    count=0
    for size in range(1,17):
        for cells in combinations(sites,size):
            faces=set(cells)
            component={cells[0]}
            queue=[cells[0]]
            while queue:
                p=queue.pop()
                for q in neighbors(p):
                    if q in faces and q not in component:
                        queue.append(q)
                        component.add(q)
            if component!=faces:
                continue
            g=Grid(frozenset(edge for p in cells for edge in sides(p)))
            if g.faces!=faces:
                continue
            count+=1
            picked=choose(g,table)
            matching,cover=matching_cover(faces)
            if len(picked)<len(faces)-len(matching):
                optimum,certificate=exact(g)
                return dict(tested=count,cells=cells,bonds=sorted(g.bonds),source=g.source,
                            selected=picked,program=from_faces(g,picked),optimum=optimum,
                            certificate=certificate)
    return dict(tested=count,cells=None)


def infer_rule(table):
    """Hypothesis search over integer utilities of each neighboring degree.

    An explanation is scored against *all* signature pairs, including
    infeasible ones, rather than a selected set of successes.
    """
    keys=list(signatures())
    x=np.array([[s.count(i) for i in range(1,5)] for s in keys],dtype=np.int16)
    y=np.array([table[s] for s in keys])
    ii,jj=np.triu_indices(len(x),1)
    truth=np.sign(y[ii]-y[jj])
    d=x[ii]-x[jj]
    best=None
    candidates=np.array(list(product(range(-5,6),repeat=4)),dtype=np.int16)
    for start in range(0,len(candidates),128):
        block=candidates[start:start+128]
        errors=np.count_nonzero(np.sign(d@block.T)!=truth[:,None],axis=0)
        for v,e in zip(block,errors):
            score=(int(e),int(abs(v).sum()),tuple(map(int,v)))
            if best is None or score<best:
                best=score
    pred=x@best[2]
    mistakes=np.where(np.sign(pred[ii]-pred[jj])!=truth)[0]
    examples=[[keys[ii[m]],keys[jj[m]]] for m in mistakes[:3]]
    return dict(degree_utilities=best[2],searched=len(candidates),errors=best[0],
                comparisons=len(ii),counterexamples=examples)


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("root",type=Path,nargs="?",default=Path("build/final"))
    root=arg.parse_args().root
    table=verified_table(PRIMARY/"echo.af")
    output(root/"lessons.jsonl.gz",lessons)
    output(root/"types.jsonl.gz",lambda: counts(root))
    output(root/"failure.jsonl.gz",lambda:[simplest_failure(table)])
    output(root/"rules.jsonl.gz",lambda:[infer_rule(table)])


if __name__=="__main__":
    main()
