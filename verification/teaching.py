"""Reconstruct all scalar supervision and solve the finite teaching problem.

Independent of the collector, learner, adjacency implementation and MIS solver.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import argparse
import json
import numpy as np


def confirm(value, reason):
    if not value:
        raise ValueError(reason)


def extract(taps):
    # A four-set supports two equal directed differences exactly when the
    # opposite pairs sum to the same value. Each four-set is found once.
    pairs=defaultdict(list)
    for i,j in combinations(taps,2):
        pairs[i+j].append((i,j))
    faces=sorted(tuple(sorted(p+q)) for v in pairs.values() for p,q in combinations(v,2))
    adj=[set() for _ in faces]
    for i,j in combinations(range(len(faces)),2):
        k=len(set(faces[i]) & set(faces[j]))
        if k:
            confirm(k==1,"nonlinear scalar witnesses")
            adj[i].add(j)
            adj[j].add(i)
    return adj


def labels(graph):
    # Enumerate independent sets by increasing last vertex, updating each
    # vertex's best forced value whenever it occurs in a set.
    n=len(graph)
    forced=[0]*n
    def extend(chosen,candidates):
        for j,x in enumerate(candidates):
            new=chosen+(x,)
            for i in new:
                forced[i]=max(forced[i],len(new))
            extend(new,[v for v in candidates[j+1:] if v not in graph[x]])
    extend((),list(range(n)))
    return forced


def attributes(graph):
    """For a degree-two v, find a path between its neighbors avoiding v."""
    desc=[]
    for v,ns in enumerate(graph):
        d=len(ns)
        s=sum(len(graph[u]) for u in ns)
        bit=0
        if d==2:
            left,right=ns
            paths=[(left,)]
            while paths:
                path=paths.pop()
                if path[-1]==right:
                    confirm(bit==0,"two cycles share a vertex of degree two")
                    t=sum(len(graph[x])==2 for x in path)+1
                    n=len(path)+1
                    bit=2+(4 if n%2 else 0)+(8<<min(2,t))+(64<<min(2,n-t))
                    continue
                for u in graph[path[-1]]:
                    if u!=v and u not in path:
                        paths.append(path+(u,))
        desc.append([d,s,bit])
    return desc


def population(bound):
    # Independent order. Remap only when checking the archived losses.
    return np.array(list(product(range(9),*([range(-bound,bound+1)]*4))),dtype=np.int32)


def losses(pop,examples):
    head,x,y,z,w=pop.T
    column={}
    result=[]
    for feature,values in examples:
        safe,unsafe=set(),set()
        best=max(values)
        for f,val in zip(feature,values,strict=True):
            key=tuple(f)
            (safe if val==best else unsafe).add(key)
            if key not in column:
                d,s,b=f
                column[key]=x*d+y*s+np.where((1<<head)&b,z*d+w*s,0)
        if not unsafe:
            result.append(np.zeros(len(pop),dtype=bool))
            continue
        good=np.maximum.reduce([column[key] for key in safe])
        bad=np.maximum.reduce([column[key] for key in unsafe])
        result.append(bad>=good)
    return np.array(result,dtype=bool)


def minimum(matrix):
    """Minimum rows covering all columns with some error. Exact set cover."""
    failed=matrix.any(axis=0)
    rows=matrix[:,failed]
    full=(1<<int(failed.sum()))-1
    def bits(row):
        return int.from_bytes(np.packbits(row,bitorder="little").tobytes(),"little")
    raw=[bits(x) for x in rows]
    unique=list(dict.fromkeys(raw))
    keep=[i for i in unique if not any(i!=j and (i|j)==j for j in unique)]
    ids=[raw.index(x) for x in keep]
    columns={}
    for i,entry in enumerate(rows[ids].T):
        options=tuple(np.flatnonzero(entry).tolist())
        columns[options]=columns.get(options,0)|(1<<i)
    ordered=sorted(columns,key=lambda x:(len(x),x))
    @lru_cache(maxsize=None)
    def solve(live):
        if not live:
            return ()
        options=next(k for k in ordered if columns[k]&live)
        candidates=[]
        for t in options:
            rest=live&~keep[t]
            path=(ids[t],)+solve(rest)
            candidates.append(tuple(sorted(path)))
        return min(candidates,key=lambda y:(len(y),y))
    chosen=solve(full)
    confirm(np.array_equal(matrix[list(chosen)].any(axis=0),failed),"cover mismatch")
    return dict(indices=chosen,distinct=len(unique),undominated=len(ids),
                states=solve.cache_info().currsize)


def universal(pop):
    """The exact same 191 inequalities, encoded via direct extrema."""
    obs,a,b,c,e=pop.T
    ok=obs==7
    # Unmarked nonleaves without a leaf neighbor have degree 2..4 and
    # neighbor degree sum between 2d and 4d. Linear, endpoints suffice.
    high=np.maximum.reduce([d*a+s*b for d in [2,3,4] for s in [2*d,4*d]])
    for k in (2,3,4):
        leaf=a+k*b
        ok &= (leaf>high) & (leaf>k*(a+b)) & (leaf>k*(a+4*b))
    for k in (3,4):
        joint=2*(a+c)+(2+k)*(b+e)
        ok &= (joint>high) & (joint>2*(a+c)+4*(b+e))
    return ok


def replay_heads(error,pop,frozen,split):
    """Bind both scored heads and the entire trajectory to recomputed fits."""
    order=sorted(range(len(pop)),key=lambda i:(sum(map(abs,pop[i,1:])),*pop[i]))
    confirm(error.sum(axis=0)[order].tolist()==frozen["losses"],"empirical risk mismatch")
    observed=frozen["exact"]
    confirm(len(observed["history"])==len(error)+1,"short history")
    expected=np.zeros(len(pop),dtype=np.int32)
    for prefix,item in enumerate(observed["history"]):
        if prefix:
            expected+=error[prefix-1]
        index=order[np.argmin(expected[order])]
        state=dict(obs=int(pop[index,0]),w=pop[index,1:].tolist(),
                   errors=int(expected[index]),perfect=int((expected==0).sum()))
        confirm(state==item,"wrong online fit")
        if prefix==split:
            confirm(state==observed["early"],"early head mismatch")
        if prefix==len(error):
            confirm(state==observed["late"],"late head mismatch")


def fourth_example():
    """Degree-two root flanked by two degree-four vertices with length-two arms."""
    g=[{1,2},{0},{0}]
    for u in (1,2):
        for _ in range(3):
            j=len(g)
            g[u].add(j)
            g.extend([{u,j+1},{j}])
    y=labels(g)
    confirm(max(y)==8 and y[0]==7,"fourth example has wrong label")
    return attributes(g),y


def run(src):
    source=json.loads((src/"source.json").read_text())
    confirm(len({tuple(t["taps"]) for t in source})==len(source),"duplicate inputs")
    examples=[]
    for row in source:
        g=extract(row["taps"])
        feat=attributes(g)
        y=labels(g)
        confirm(feat==row["features"] and y==row["savings"],"replay mismatch")
        confirm(max(map(len,g))<=3 and max(y)==row["optimum_saving"],"incorrect split")
        examples.append((feat,y))
    frozen=json.loads((src/"joint.json").read_text())
    confirm([row["family"] for row in source]==["trees"]*17+["cycles"]*208,"phase split")
    out={"examples":len(source),"root_labels":sum(len(y) for x,y in examples),"classes":{}}
    for bound in (1,2,3,4,5):
        pop=population(bound)
        error=losses(pop,examples)
        perfect=~error.any(axis=0)
        passes=universal(pop)
        confirm(not np.any(passes&~perfect),"safe program failed on training")
        # A separate finite refutation for every excluded head, including
        # all other observations. This direction uses no cutoff theorem.
        four=losses(pop,[examples[i] for i in [0,4,191]]+[fourth_example()])
        confirm(np.array_equal(~four.any(axis=0),passes),"four examples disagree with cutoff")
        counts=dict(size=len(pop),perfect=int(perfect.sum()),universal=int(passes.sum()))
        out["classes"][str(bound)]=counts
        if bound==2:
            replay_heads(error,pop,frozen,17)
            cover=minimum(error)
            ids=cover["indices"]
            cover["examples"]=[source[i]["name"] for i in ids]
            cover["remaining"]=[int((~error[list(ids[:i])].any(axis=0)).sum())
                                for i in range(len(ids)+1)]
            cover["omission"]=[int((~error[[j for j in ids if j!=i]].any(axis=0)).sum()) for i in ids]
            out["teaching"]=cover
            out["teachers"]=[source[i]["taps"] for i in ids]
            print("minimum",cover,flush=True)
        print(bound,counts,flush=True)
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--src",type=Path,default=Path("results/compression"))
    parser.add_argument("--out",type=Path,default=Path("build/teaching.json"))
    opts=parser.parse_args()
    report=run(opts.src)
    opts.out.parent.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(report,indent=2,sort_keys=True)+"\n"
    if opts.out.exists():
        confirm(opts.out.read_text()==raw,"different existing report")
    else:
        opts.out.write_text(raw)
