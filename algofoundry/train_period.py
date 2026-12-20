"""Fit an edit policy using only counterfactual goals invented from small tables."""
import argparse
from math import cos,pi
from pathlib import Path
from time import perf_counter,process_time
import numpy as np
from .scan import check
from .scan_search import save
from .period_search import (build,random,initialize,encode,decode,loss_gradient,search,PLAN)

STAGES=((7,11,13),(17,19),(23,29,31))
BATCH=64
ALTERNATIVES=24


def batch(space,stream,n=BATCH,k=ALTERNATIVES,broken=False):
    # Draw an attainable but in general nonconstant target by editing a
    # subset of a random state. Hide the target choices. The first edit is
    # the training label, and the others are alternative edits in that state.
    p=space.p
    active=np.flatnonzero(np.ptp(space.classes,axis=1)>0)
    states=stream.integers(0,p,(n,p))
    ids=np.arange(n)[:,None]
    order=active[np.argsort(stream.random((n,len(active))),axis=1)]
    counts=stream.integers(1,1+max(1,len(active)//2),size=n)
    other=stream.choice(active,size=(n,k-1))
    ix=np.concatenate((order,other),axis=1)
    old=states[ids,ix]
    target=stream.integers(0,p,old.shape)
    same=space.classes[ix,old]==space.classes[ix,target]
    # Conditional on the state there may be a very large null class.
    # Sample all legal alternatives in each row by uniform rank.
    if np.any(same):
        a,b=ix[same],old[same]
        valid=space.classes[a]!=space.classes[a,b,None]
        choice=(stream.random(len(a))*valid.sum(axis=1)).astype(np.int64)
        target[same]=(valid.cumsum(axis=1)>choice[:,None]).argmax(axis=1)
    z=space.steps[ix,target]-space.steps[ix,old]
    x=-np.sum(z[:,:len(active)]*(np.arange(len(active))[None,:,None]<counts[:,None,None]),axis=1)
    if broken:
        x=x[stream.permutation(n)]
    deltas=np.concatenate((z[:,:1],z[:,len(active):]),axis=1)
    variance=np.maximum(.25,np.mean(x*x,axis=1))
    return variance,deltas*x[:,None,:],.5*deltas**2


def fit(spaces,seed,steps=128,mode="learn"):
    rng=random(f"{PLAN}/period-stream/{seed}")
    w=initialize(seed)
    means={name:np.zeros_like(a) for name,a in w.items()}
    squares={name:np.zeros_like(a) for name,a in w.items()}
    history=[]
    checkpoints={0:encode(w)}
    for stage,periods in enumerate(STAGES):
        previous=sum(STAGES[:stage],())
        for j in range(steps):
            back=rng.random()<.2
            choose=previous if previous and back else periods
            if mode=="repeat":
                choose=STAGES[0]
            elif mode=="last":
                choose=STAGES[-1]
            p=int(rng.choice(choose))
            s=spaces[p]
            args=batch(s,rng,broken=mode=="broken")
            loss,grad=loss_gradient(w,s.eig,*args)
            history.append([p,loss])
            t=len(history)
            rate=.001+.006*(1+cos(pi*j/steps))
            for key in w:
                means[key]=.9*means[key]+.1*grad[key]
                squares[key]=.99*squares[key]+.01*grad[key]**2
                w[key]-=rate*means[key]/(1.-.9**t)/(np.sqrt(squares[key]/(1.-.99**t))+1.e-8)
            if j+1==steps:
                checkpoints[t]=encode(w)
    return dict(seed=seed,kind=mode,steps=steps,history=history,checkpoints=checkpoints)


def development(steps):
    spaces={p:build(p) for p in sum(STAGES,())}
    for p,s in spaces.items():
        print("spectrum",p,np.round(s.eig,2).tolist(),flush=True)
    start=process_time()
    trial=fit(spaces,101,steps)
    print("train",process_time()-start,"loss",
          [round(float(np.mean([row[1] for row in trial["history"][j:j+32]])),3)
           for j in range(0,3*steps,32)],flush=True)
    actors={s:s for s in ("square","root","white")}
    actors.update({str(k):decode(w) for k,w in trial["checkpoints"].items()})
    for p in (17,23,29,31):
        space=spaces[p]
        stats={name:[] for name in actors}
        for case in range(12):
            rnd=random(f"{PLAN}/pilot/{p}/{case}")
            start=rnd.integers(0,p,p)
            order=rnd.integers(0,2**31,(p*2,p,p))
            for name,actor in actors.items():
                sol=search(space,actor,start,order,steps=2*p,tenure=2)
                stats[name].append(sol["iterations"] if sol["success"] else 2*p+1)
        print(p,{k:(sum(x<=2*p for x in v),sum(v)) for k,v in stats.items()},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps",type=int,default=128)
    development(parser.parse_args().steps)
