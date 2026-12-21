"""Pilot comparison on the exposed derivative, forecast and block cases."""
from fractions import Fraction as F
from pathlib import Path
from time import process_time,perf_counter
import argparse
import numpy as np

from algofoundry.scan import check
from algofoundry.scan_search import read,save
from algofoundry.adjacent_model import losses,targets
from algofoundry.adjacent_signals import FEATURES
from algofoundry.marginal_source import unpack
from algofoundry.marginal import Batch,train,encode,initialize,value,effective

TAGS=("derivative","forecast","block")


def load(src,cache):
    check(read(src/"inputs.json")==read(cache/"inputs.json"),"pilot inputs")
    entries=[]
    for tag in TAGS:
        for p in sorted(src.glob("*-*.json")):
            if p.stem.startswith(("change-","missing-")):
                continue
            if tag=="derivative" and p.stem[0].isdigit() or p.stem.startswith(tag+"-"):
                d=read(p)
                x,q=unpack(d,cache)
                check(d["spec"]["family"]==tag,"wrong pilot family")
                entries.append((d,x,q))
    check(len(entries)==252 and entries[191][0]["spec"]["family"]=="derivative","training order")
    return entries


def evaluate(entries,z,threshold=1.e-7):
    hits=[0,0,0]
    indices=[]
    for (r,x,v),logits in zip(entries,z,strict=True):
        i=0
        while i<len(logits):
            i=2*i+1+int(logits[i]>threshold)
        i-=len(logits)
        hits[TAGS.index(r["spec"]["family"])]+=int(r["costs"][i]<=F(r["limit"])*(1<<r["bits"]))
        indices.append(i)
    return dict(hits=hits,indices=indices)


def score(entries,w):
    return evaluate(entries,[(v[:,0]-v[:,1])@w for r,x,v in entries])


def measure(entries,w):
    A,p=effective(w)
    def differences():
        for r,x,v in entries:
            a=value(x,A,p)
            yield np.round(a[:,0]-a[:,1],6)
    return evaluate(entries,differences(),0.)


def linear(X,y,lam):
    w=np.zeros(X.shape[1])
    for _ in range(15):
        prob=1/(1+np.exp(np.clip(-X@w,-60,60)))
        g=X.T@((prob-(y>0))*abs(y))+lam*w
        H=(X.T*(prob*(1-prob)*abs(y)))@X+lam*np.eye(len(w))
        w-=np.linalg.solve(H,g)
    return w


def run(src,cache,out,cost=None):
    start=process_time(),perf_counter()
    entries=load(src,cache)
    stats={}
    fixed={}
    fitted={}
    for i,key in enumerate(FEATURES):
        w=np.eye(len(FEATURES))[i]
        if 2<=i<23:
            w[0]=1
        fixed[key]=score(entries,w)
        print(key,fixed[key]["hits"],flush=True)
    X=np.concatenate([v[:,0]-v[:,1] for r,x,v in entries[:192]])
    for mode in ("learn","forced","excess"):
        y=np.concatenate([targets(losses(r,mode)) for r,x,v in entries[:192]])
        for lam in (.01,.1,1.,10.):
            w=linear(X,y,lam)
            label=f"{mode}-{lam}"
            fitted[label]=dict(weights=w.tolist(),**score(entries,w))
            print(label,fitted[label]["hits"],flush=True)
    stats["pilot"]=dict(cpu=process_time()-start[0],wall=perf_counter()-start[1])
    rng=np.random.default_rng(101)
    blocks=[[(entries[j][0],entries[j][1]) for j in ids] for ids in rng.permutation(192).reshape(-1,8)]
    sequence=rng.integers(len(blocks),size=192).tolist()
    studies={}
    for mode in ("learn","forced","excess","broken"):
        now=process_time(),perf_counter()
        packed=[Batch.build(a,mode,818+j) for j,a in enumerate(blocks)]
        w=initialize(101)
        history=[]
        weights={}
        scores={}
        def observe(j):
            weights[j]=encode(w)
            scores[j]=measure(entries,w)
            print(mode,j,scores[j]["hits"],flush=True)
        observe(0)
        for j,step in enumerate(train(w,packed,sequence),1):
            history.append(step)
            if j in (48,96,192):
                observe(j)
        studies[mode]=dict(checkpoints=weights,scores=scores,history=history)
        stats[mode]=dict(cpu=process_time()-now[0],wall=perf_counter()-now[1])
    save(out,dict(keys=[r["key"] for r,x,q in entries],families=TAGS,fixed=fixed,fits=fitted,
                  training=studies))
    if cost:
        save(cost,stats)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    run(**vars(p.parse_args()))
