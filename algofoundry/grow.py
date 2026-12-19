"""Fit small graph programs and acquire additional examples by disagreement.

The learner has no cycle labels, end-block subroutine or universal tests.
The query pool is built separately by a teacher. Costs are revealed only
when a task has been selected. See docs/discovery-plan.md.
"""
from collections import deque
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import argparse
import json
import time
import numpy as np

from .bridge import encode
from .cactus import as_matrix
from .compress import reconstruct,bridge,ring,write
from verification.structures import independent

RADII=(0,1,2,4,8,None)
OPS=("<","=",">")
FIELD=("one","degree","crossings","outside")
PROGRAMS=[None]+[(r,g,i,j,op) for r in RADII for g in range(1,5)
                 for i,j in combinations(range(4),2) for op in OPS]
WEIGHTS=np.asarray(list(product(range(-2,3),repeat=4)),dtype=np.int16)
P,W=len(PROGRAMS),len(WEIGHTS)
N=P*W
IDS=np.arange(N)
DEPTH=np.array([-1]+[RADII.index(p[0]) for p in PROGRAMS[1:]])
L1=np.abs(WEIGHTS).sum(axis=1)
RANK=np.lexsort((IDS%W,IDS//W,L1[IDS%W],DEPTH[IDS//W]))


def routine(j):
    p=PROGRAMS[j]
    if p is None:
        return {"return":0}
    r,g,i,k,op=p
    return dict(degree=g,rounds=r if r is not None else "until_stable",
                left=FIELD[i],relation=op,right=FIELD[k])


def materialize(idx):
    i,j=divmod(int(idx),W)
    return dict(id=int(idx),program=routine(i),coefficients=WEIGHTS[j].tolist())


def relation(u,v,op):
    if op=="<":
        return u<v
    if op=="=":
        return u==v
    if op==">":
        return u>v
    raise ValueError("unsupported comparison")


def measure(graph,v,limit):
    """One uniform rooted instruction. Read the boundary of the reached set."""
    selected={v}
    g=len(graph[v])
    queue=deque([(v,0)])
    while queue:
        a,r=queue.popleft()
        if limit is not None and r>=limit:
            continue
        for b in graph[a]:
            if b not in selected and len(graph[b])==g:
                selected.add(b)
                queue.append((b,r+1))
    outside=[b for a in selected for b in graph[a] if b not in selected]
    return (1,g,len(outside),len(set(outside))),len(selected)


def feature_matrix(graph):
    """Evaluate every candidate, sharing expansions with equal radius and root."""
    n=len(graph)
    flag=np.zeros((P,n),dtype=np.int16)
    inspections=0
    for j,radius in enumerate(RADII):
        raw=[]
        for u in range(n):
            row,k=measure(graph,u,radius)
            inspections+=k
            raw.append(row)
        raw=np.array(raw,dtype=np.int32).T
        for p in range(1+j*72,1+(j+1)*72):
            _,g,i,k,op=PROGRAMS[p]
            flag[p]=(raw[1]==g)&relation(raw[i],raw[k],op)
    x=np.array([(len(ns),sum(len(graph[w]) for w in ns)) for ns in graph],dtype=np.int16)
    return flag,x,inspections


def errors(features,values):
    y=np.asarray(values)
    best=y==max(values)
    if best.all():
        return np.zeros(N,dtype=np.int16)
    flags,x,_=features
    patterns,mapping=np.unique(flags,axis=0,return_inverse=True)
    std=WEIGHTS[:,:2]@x.T
    inc=WEIGHTS[:,2:]@x.T
    scores=std[None,:,:]+inc[None,:,:]*patterns[:,None,:]
    bad=scores[:,:,~best].max(axis=2)>=scores[:,:,best].max(axis=2)
    return bad[mapping.reshape(-1)].reshape(-1).astype(np.int16)


def predict(features,ids):
    flags,x,visits=features
    p,w=ids//W,WEIGHTS[ids%W]
    scores=w[:,:2]@x.T+(w[:,2:]@x.T)*flags[p]
    top=scores==scores.max(axis=1)[:,None]
    _,counts=np.unique(np.packbits(top,axis=1),axis=0,return_inverse=True)
    return top,counts.reshape(-1)


def task(arms,k):
    graph=(bridge(2*k+1,(ring(2*k+1),)),)*arms
    t,faces=as_matrix(graph)
    return t


def unlabeled(k):
    scalar=encode(task(3,k))
    return [e[2] for e in scalar.edges]


def collect(dst):
    folder=Path(dst)
    folder.mkdir(parents=True,exist_ok=True)
    raw=json.loads(Path("results/compression/source.json").read_bytes())
    # Ignore archived features. The two inputs below are the entire interface.
    data=[(row["taps"],row["savings"]) for row in raw]
    loss=np.zeros(N,dtype=np.int16)
    path=[]
    total_visits=0
    for i,(taps,labels) in enumerate(data):
        graph=reconstruct(taps)
        features=feature_matrix(graph)
        total_visits+=features[-1]
        loss+=errors(features,labels)
        winner=int(RANK[loss[RANK].argmin()])
        path.append([i+1,winner,int(loss[winner]),int(np.sum(loss==0))])
    ids=RANK[loss[RANK]==0]
    if not len(ids):
        raise ValueError("no perfect candidate")
    print("settings",N,"source survivors",len(ids),"winner",materialize(ids[0]),flush=True)
    base=dict(settings=N,loss_sha256=sha256(loss.astype("<i2").tobytes()).hexdigest(),
              training=path,initial_ids=ids.tolist(),visits=total_visits)
    paths={}
    paths["source.json"]=write(folder/"source.json",base)
    features=[]
    graphs=[]
    pool=[]
    predictions=[]
    columns=[]
    for k in range(1,10):
        taps=unlabeled(k)
        graph=reconstruct(taps)
        desc=feature_matrix(graph)
        votes,codes=predict(desc,ids)
        predictions.append(votes)
        columns.append(codes)
        graphs.append(graph)
        features.append(desc)
        pool.append(dict(k=k,taps=taps,choices=len(graph),visited=desc[-1],
                         distinct=int(max(codes))+1))
    profiles=np.stack(columns,axis=1)
    total=len(ids)
    eliminated=np.zeros(total,dtype=np.int32)
    log=[]
    live=np.arange(total)
    remaining=list(range(9))
    while remaining:
        ds={i:disagreement(profiles,live,i) for i in remaining}
        pick=min(remaining,key=lambda i:(-ds[i],len(graphs[i]),i))
        remaining.remove(pick)
        # First access to the optimal labels for this query occurs here.
        optimum,actual=independent(graphs[pick])
        pool[pick].update(optimum=optimum,labels=actual)
        wrong=np.any(predictions[pick][:,np.array(actual)<optimum],axis=1)
        if not np.array_equal(wrong,errors(features[pick],actual)[ids].astype(bool)):
            raise ValueError("prediction reconstruction disagrees")
        eliminated|=wrong.astype(np.int32)<<pick
        live=live[~wrong[live]]
        if not len(live):
            raise ValueError("pool has no perfect candidate")
        state=dict(k=pick+1,disagreement={str(k+1):v for k,v in ds.items()},
                   remaining=len(live),selected=materialize(ids[live[0]]))
        print(pick+1,len(live),state["selected"],flush=True)
        log.append(state)
    paths["pool.json"]=write(folder/"pool.json",pool)
    paths["selected.json"]=write(folder/"selected.json",log[-1]["selected"])
    paths["active.json"]=write(folder/"active.json",log)
    paths["profiles.json"]=write(folder/"profiles.json",
        dict(codes=profiles.tolist(),wrong=eliminated.tolist(),
             unique=int(len(np.unique(profiles,axis=0))),
             scores_computed=int(sum(len(g) for g in graphs)*total)))
    other={}
    for label in ("distinct","ascending","descending","repeat"):
        unused=list(range(9))
        live=np.arange(total)
        result=[]
        for step in range(9):
            if label=="distinct":
                _,unique=np.unique(profiles[live],axis=0,return_index=True)
                one=live[unique]
                pick=min(unused,key=lambda i:(-disagreement(profiles,one,i),len(graphs[i]),i))
            elif label=="ascending":
                pick=step
            elif label=="descending":
                pick=8-step
            else:
                pick=0
            if label!="repeat":
                unused.remove(pick)
            live=live[(eliminated[live]&(1<<pick))==0]
            result.append(dict(k=pick+1,remaining=len(live),selected=materialize(ids[live[0]])))
        other[label]=result
    paths["comparators.json"]=write(folder/"comparators.json",other)
    # Record the selected program for every subset before any generalization test.
    subsets=[]
    for mask in range(512):
        group=np.flatnonzero((eliminated&mask)==0)
        subsets.append([int(ids[group[0]]),len(group)])
    paths["subsets.json"]=write(folder/"subsets.json",subsets)
    write(folder/"freeze.json",paths)


def disagreement(profiles,indices,task_id):
    counts=np.bincount(profiles[indices,task_id]).astype(np.int64)
    return (len(indices)**2-int(counts@counts))//2


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/growth"))
    folder=p.parse_args().out
    start=time.process_time()
    collect(folder)
    print("parent CPU",time.process_time()-start)
