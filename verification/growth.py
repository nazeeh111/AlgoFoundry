"""Independent audit of program selection and the pool acquisition policy.

Rebuild labels, components, feature sets, all fits and selected query orders.
Uses an independent feature compiler. It has no imports from the learner.
"""
from __future__ import annotations
from collections import Counter,deque
from itertools import combinations,product
from fractions import Fraction
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np

from .teaching import extract,labels,confirm
from .basis import comparisons

R=(0,1,2,4,8,None)
NS=("one","degree","crossings","outside")


def parse(i):
    j,a=divmod(int(i),625)
    w=[0]*4
    for n in [3,2,1,0]:
        a,t=divmod(a,5)
        w[n]=int(t)-2
    if not j:
        return 0,None,0,0,None,tuple(w)
    u,op=divmod(j-1,3)
    u,k=divmod(u,6)
    u,d=divmod(u,4)
    l,r=list(combinations(range(4),2))[k]
    return d+1,R[u],l,r,op,tuple(w)


def display(i):
    d,r,l,j,op,w=parse(i)
    if not d:
        p={"return":0}
    else:
        p={"degree":d,"rounds":"until_stable" if r is None else r,
           "left":NS[l],"right":NS[j],"relation":"<=>"[op]}
    return dict(id=int(i),program=p,coefficients=list(w))


def tests(graph):
    """All observations via repeated set union. No BFS or cycle labels."""
    n=len(graph)
    degree=[len(q) for q in graph]
    nxt=[{u for u in graph[i] if degree[u]==degree[i]} for i in range(n)]
    classes=[{i} for i in range(n)]
    rounds={}
    t=0
    while True:
        if t in R:
            rounds[t]=classes
        grown=[set.union(c,*(nxt[x] for x in c)) for c in classes]
        if grown==classes:
            break
        classes=grown
        t+=1
    obs=np.zeros((433,n),dtype=np.int16)
    for ri,radius in enumerate(R):
        for v,part in enumerate(rounds.get(radius,classes)):
            edges=[j for u in part for j in graph[u] if j not in part]
            xs=[1,degree[v],len(edges),len(set(edges))]
            offset=1+72*ri+18*(degree[v]-1)
            for j,(a,b) in enumerate(combinations(xs,2)):
                obs[offset+3*j+int(a>=b)+int(a>b),v]=1
    attrs=np.array([[degree[i],sum(degree[v] for v in row)] for i,row in enumerate(graph)],
                   dtype=np.int16)
    return obs,attrs


def analytical(graph,k):
    """Find the hub from its three equivalent distances to outer junctions."""
    roots=[v for v,a in enumerate(graph) if len(a)==3]
    confirm(len(roots)==4,"expected four junctions")
    def distances(r):
        d={r:0}
        q=deque([r])
        while q:
            u=q.popleft()
            for v in graph[u]:
                if v not in d:
                    d[v]=1+d[u]
                    q.append(v)
        return d
    dist=min((distances(r) for r in roots),key=lambda d:sum(d[x] for x in roots))
    confirm(sorted(dist[r] for r in roots)==[0]+[2*k+1]*3,"asymmetric spokes")
    return [6*k+1-int(dist[v]<=2*k+1 and dist[v]%2==1) for v in range(len(graph))]


def unique_labels(graph,y,coefs):
    flags,attrs=tests(graph)
    good=np.array(y)==max(y)
    by_mask={}
    matrix=[]
    for row in flags:
        key=row.tobytes()
        if key not in by_mask:
            X=np.hstack((attrs,attrs*row[:,None]))
            scores=coefs@X.T
            by_mask[key]=np.any((scores==scores.max(axis=1,keepdims=True))&~good,axis=1)
        matrix.append(by_mask[key])
    return np.array(matrix).ravel()


def universal(i):
    d,r,l,j,c,w=parse(i)
    if d!=2 or r is not None:
        return False
    def value(tag):
        s=tag.strip("*")
        marked=tag.endswith("*")
        bit=0
        if len(s)==2:
            row=[1,2,2,2-int(marked)]
            a,b=row[l],row[j]
            bit=int((a<b,a==b,a>b)[c])
        return len(s)*(w[0]+bit*w[2])+sum(map(int,s))*(w[1]+bit*w[3])
    return all(value(g)>value(s) for g,s in comparisons())


def audit(src,report=None,controls=None):
    def get(k):
        return json.loads((src/(k+".json")).read_bytes())
    for path,d in get("freeze").items():
        confirm(hashlib.sha256((src/path).read_bytes()).hexdigest()==d,"stale growth record")
    sample=get("source")
    previous=json.loads(Path("results/compression/source.json").read_bytes())
    W=np.array(list(product(range(-2,3),repeat=4)),dtype=np.int16)
    losses=np.zeros(625*433,dtype=np.int16)
    pref=sorted(range(len(losses)),key=lambda i:((-1 if i<625 else (i//625-1)//72),
                                                 sum(abs(int(y)) for y in W[i%625]),i))
    confirm(len(previous)==len(sample["training"])==225,"source count")
    order=np.array(pref)
    for step,(row,log) in enumerate(zip(previous,sample["training"]),1):
        graph=extract(row["taps"])
        y=labels(graph)
        confirm(y==row["savings"],"source value")
        losses+=unique_labels(graph,y,W)
        idx=int(order[np.argmin(losses[order])])
        confirm(log==[step,idx,int(losses[idx]),int((losses==0).sum())],"fit order")
    confirm(hashlib.sha256(losses.astype("<i2").tobytes()).hexdigest()==sample["loss_sha256"],"loss")
    ids=order[losses[order]==0].tolist()
    confirm(ids==sample["initial_ids"],"initial versions")
    print("all 225 updates, predictions over",len(losses),"settings verified",flush=True)
    names=get("profiles")
    votes=[]
    masks=[0]*len(ids)
    pool=get("pool")
    for t,entry in enumerate(pool):
        g=extract(entry["taps"])
        y=analytical(g,t+1)
        confirm(y==entry["labels"],"analytical pool labels")
        flags,X=tests(g)
        predictions=[]
        for m,idx in enumerate(ids):
            u,v=divmod(idx,625)
            score=np.c_[X,X*flags[u,:,None]]@W[v]
            predicted=tuple(np.flatnonzero(score==max(score)).tolist())
            predictions.append(predicted)
            if any(y[i]<max(y) for i in predicted):
                masks[m]|=1<<t
        check_codes=[r[t] for r in names["codes"]]
        confirm(len(set(zip(check_codes,predictions)))==len(set(check_codes))==len(set(predictions)),
                "incorrect vote partition")
        votes.append(predictions)
    confirm(masks==names["wrong"],"winners")
    whole=list(zip(*votes))
    confirm(len(set(whole))==names["unique"],"prediction profile count")
    for tag,timeline in [("active",get("active")),("distinct",get("comparators")["distinct"])]:
        remaining=set(range(len(pool)))
        alive=list(range(len(ids)))
        for checkpoint in timeline:
            use=(list({whole[j]:j for j in alive}.values()) if tag=="distinct" else alive)
            def criterion(j):
                count=Counter(votes[j][i] for i in use)
                return sum(n*n for n in count.values()),j
            t=min(remaining,key=criterion)
            confirm(t+1==checkpoint["k"],"query mismatch")
            remaining.remove(t)
            alive=[i for i in alive if not masks[i]&(1<<t)]
            confirm(checkpoint["remaining"]==len(alive) and
                    checkpoint["selected"]==display(ids[alive[0]]),"program path")
        confirm(len(remaining)==0,"short trajectory")
    confirm(get("selected")==get("active")[-1]["selected"],"selected head")
    if controls:
        extra=json.loads(controls.read_bytes())
        complete=losses.copy()
        isolated=np.zeros_like(complete)
        def confirm_loss(a,r):
            confirm(r==dict(digest=hashlib.sha256(a.astype("<i2").tobytes()).hexdigest(),
                            errors=int(a.min()),perfect=int(np.sum(a==0)),
                            winner=display(order[np.argmin(a[order])])), "counterfactual fit")
        for entry,obs in zip(extra["trajectories"],get("active"),strict=True):
            t=obs["k"]-1
            confirm(entry["k"]==t+1,"control query")
            case=pool[t]
            err=unique_labels(extract(case["taps"]),case["labels"],W).astype(np.int16)
            complete+=err
            isolated+=err
            for key,a in [("single",err),("pool_prefix",isolated),("cumulative",complete)]:
                confirm_loss(a,entry[key])
            confirm(entry["cumulative"]["winner"]==obs["selected"] and
                    entry["cumulative"]["perfect"]==obs["remaining"],"elimination inequivalence")
        confirm(display(241563)["coefficients"]==[0,0,0,1] and extra["path_scores"]==[0,0,0] and
                extra["trajectories"][-1]["pool_prefix"]["winner"]==display(241563) and
                extra["trajectories"][1]["single"]["winner"]==display(241563),"path witness")
        print("all acquisition losses and source ablations agree",flush=True)
    if not report:
        return
    success={k for k in ids if universal(k)}
    certificates=json.loads((report/"certificates.json").read_bytes())
    confirm({int(i) for i,h in certificates.items() if h["exact"]}==success,"certificate set")
    confirm(set(map(int,certificates))==set(ids),"missing decision")
    summary=json.loads((report/"summary.json").read_bytes())
    labels_by_step=[]
    first=[]
    for mask,(winner,n) in enumerate(get("subsets")):
        still=[i for i,b in zip(ids,masks) if mask&b==0]
        confirm(len(still)==n and winner==still[0],"bad subset")
        first.append(winner in success)
        labels_by_step.append(sum(v["choices"] for j,v in enumerate(pool) if mask>>j&1))
    # Exact expectation using the monotonicity of retaining a perfect
    # universally correct head, plus individual transition probabilities.
    q=Fraction(0)
    c=Fraction(0)
    for mask in range(511):
        if first[mask]:
            continue
        size=mask.bit_count()
        q+=Fraction(1,math.comb(9,size))
        c+=Fraction(labels_by_step[-1]-labels_by_step[mask],(9-size)*math.comb(9,size))
    confirm(len(first)==512 and all(h==bool(i&256) for i,h in enumerate(first)),
            "did not isolate the decisive query")
    confirm(first[-1] and summary["uniform"]["misses"]==0,"unresolved orders")
    confirm(str(q)==summary["uniform"]["queries"] and str(c)==summary["uniform"]["labels"],
            "incorrect uniform comparison")
    print("certified initial",len(success),"of",len(ids),"uniform first hit",q,c,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/growth"))
    p.add_argument("--report",type=Path)
    p.add_argument("--controls",type=Path)
    args=p.parse_args()
    audit(args.src,args.report,args.controls)
