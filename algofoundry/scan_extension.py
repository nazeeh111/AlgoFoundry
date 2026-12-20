"""Which source examples are sufficient when the scanner may stop early?

The first five examples are replayed unchanged. The learner then asks for
labels on disagreements and can invert another scanner to synthesize fresh
inputs. The subset teacher is independent of all response predictors.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
from time import process_time,perf_counter
import argparse
import json
import numpy as np
from .scan import catalog,check,decode,encode,reverse
from .train_scan import pool,write

PLAN="4862224c8851c7d1526f4eb93e2577959c204006"
LIMITS=(1,2,3,4,5,6,0)  # Zero means unlimited.
PROGRAMS=catalog()
SIZE=len(PROGRAMS)*49


def settings(j):
    i,r=divmod(int(j),49)
    b,c=divmod(r,7)
    return dict(**encode(PROGRAMS[i]),register=LIMITS[b],cap=LIMITS[c])


def encode_state(ids):
    choice=settings(ids[0]) if len(ids) else None
    bits=np.zeros(SIZE,dtype=np.uint8)
    bits[ids]=1
    buf=np.packbits(bits,bitorder="little").tobytes()
    return dict(choice=choice,count=len(ids),digest=sha256(buf).hexdigest(),
                indices=ids.tolist() if len(ids)<=1024 else None)


def batch(values,ids):
    """Execute the current assignments with identical kernels for all methods.

    State at pass j, position i depends only on position i-1 and the
    previous pass at i. The longest dependence chain has length <= 8.
    Every step increases a bound on magnitudes by at most 8B+1.
    """
    check(values and len(values[0])<=8 and all(len(s)==len(values[0]) and
          max(map(abs,s))<=256 for s in values),"register input bounds")
    unique,pack=np.unique(ids//7,return_inverse=True)
    pack=pack.reshape(-1)
    models=np.array([(*PROGRAMS[k//7][0],PROGRAMS[k//7][1],LIMITS[k%7]) for k in unique],dtype=np.int64)
    cap=np.array(LIMITS,dtype=np.uint8)[ids%7]
    length=len(values[0])
    stop=np.where((cap==0)|(cap>=length),length,cap)
    out=np.full((len(values),len(unique)),length,dtype=np.uint8)
    for direction in (-1,1):
        loc=np.where(models[:,7]==direction)[0]
        if not len(loc):
            continue
        block_size=max(1,64000//len(loc))
        for offset in range(0,len(values),block_size):
            raw=np.array(values[offset:offset+block_size],dtype=np.int64)[:,::direction]
            rows,cols=np.indices((len(raw),len(loc))).reshape(2,-1)
            cols=loc[cols]
            data=raw[rows]
            for j in range(length):
                a,b,c,d,e,f,g,_,bound=models[cols].T
                bound=np.where(bound==0,9**8*257,bound)
                h=np.zeros(len(cols),dtype=np.int64)
                trans=[]
                for x in data.T:
                    v=a*h+b*x+c*np.abs(h)+d*np.abs(x)+e*np.abs(h+x)+f*np.abs(h-x)+g*(h==x)
                    h=np.minimum(bound,np.maximum(-bound,v))
                    trans.append(h)
                hit=h!=0
                out[offset+rows[hit],cols[hit]]=j
                if j==length-1 or np.all(hit):
                    break
                rows=rows[~hit]
                cols=cols[~hit]
                data=np.stack(trans[:-1],axis=1)[~hit]
    return np.minimum(out[:,pack],stop)


def table(inputs,ids):
    # Group by width, while keeping the original deterministic input order.
    result=np.empty((len(inputs),len(ids)),dtype=np.uint8)
    for width in sorted(set(map(len,inputs))):
        rows=[k for k,s in enumerate(inputs) if len(s)==width]
        result[rows]=batch([inputs[k] for k in rows],ids)
    return result


def ask(x):
    """Count subsets explicitly for the signed histogram. No scan involved."""
    events=[]
    for j in range(len(x)):
        sizes=[0,0]
        for i,v in enumerate(x):
            if v:
                for _ in range(abs(v)):
                    sizes[int(v<0)]+=sum(1 for _ in combinations(range(i),j))
        events.append(sizes)
        if sizes[0]!=sizes[1]:
            return events
    raise ValueError("no distinction")


def update(ids,x,answers):
    predictions=table([x],ids)[0]
    return ids[predictions==answers]


def phase(ids,inputs,order="active"):
    inputs=sorted(set(inputs))
    events=[]
    cost=Counter(profiles=0,votes=0,orders=0)
    if not inputs:
        return ids,dict(cost=cost,history=events,after=encode_state(ids),size=0)
    estimates=table(inputs,ids)
    while True:
        n=len(ids)
        if not n:
            break
        disagreement=n*n-sum((estimates==i).sum(axis=1,dtype=np.int64)**2
                             for i in range(1+max(map(len,inputs))))
        if order=="active":
            k=int(np.argmax(disagreement))
            cost["votes"]+=n*len(inputs)
        else:
            choices=[i for i,f in enumerate(disagreement) if f]
            k=choices[0] if choices else len(inputs)-1
            cost["votes"]+=n*(k+1)
        if not disagreement[k]:
            break
        x=inputs[k]
        observations=ask(x)
        label=len(observations)-1
        row=estimates[k]
        votes=np.bincount(row,minlength=len(x)+1).tolist()
        ok=row==label
        ids=ids[ok]
        estimates=estimates[:,ok]
        check(len(ids)>0,"empty active posterior")
        events.append(dict(input=x,label=label,observations=observations,votes=votes,after=encode_state(ids)))
        cost.update(dict(profiles=1,votes=0,orders=label+1))
    return ids,dict(cost=cost,history=events,after=encode_state(ids),size=len(inputs))


def propose(kind,code=None,seed=None):
    """Twenty-eight attempts. Filtering never consults an oracle label."""
    rng=Random(int(sha256((PLAN+"/proposal-"+str(seed)).encode()).hexdigest(),16))
    cases=[]
    for depth in range(1,8):
        for amp in (-2,-1,1,2):
            if kind=="inverse":
                x=reverse(code,(amp,),depth)
            elif kind=="binomial":
                x=tuple(amp*(-1)**i*comb(depth,i) for i in range(depth+1))
            else:
                u=[0]*(depth+1)
                for sign in (1,-1):
                    for _ in range(abs(amp)*2**(depth-1)):
                        site=rng.randrange(depth+1) if kind=="random" else (0 if sign==1 else depth)
                        u[site]+=sign*(1 if amp>0 else -1)
                x=tuple(u)
            reason=("ambiguous" if x is None else "empty" if not any(x) else
                    "unbalanced" if sum(x) else "eligible")
            cases.append(dict(depth=depth,amplitude=amp,input=x,reason=reason))
    return cases


def new_pool(proposals,old):
    return sorted({p["input"] for p in proposals if p["reason"]=="eligible"}-set(old))


def optimum(ids,inputs):
    """Retrospective lower bound from exact cover on the proposed pool.

    Each vertex of this directed search is a surviving subset of the
    initial ids. Breadth-first distance is the minimum profile count.
    """
    predictions=table(inputs,ids)
    labels=[len(ask(x))-1 for x in inputs]
    bitsets=[]
    for est,y in zip(predictions,labels):
        bitsets.append(sum(1<<int(i) for i in np.flatnonzero(est==y)))
    initial=(1<<len(ids))-1
    goal=initial
    for s in bitsets:
        goal&=s
    seen={initial:()}
    queue=[initial]
    for u in queue:
        if u==goal:
            break
        for i,mask in enumerate(bitsets):
            nxt=mask&u
            if nxt not in seen:
                seen[nxt]=seen[u]+(i,)
                queue.append(nxt)
    return dict(count=len(seen[goal]),inputs=[inputs[i] for i in seen[goal]],states=len(seen),
                labels_checked=len(labels),orders_checked=sum(labels)+len(labels),target=goal.bit_count())


def train(src,out,cost):
    start,clock=process_time(),perf_counter()
    out.mkdir(parents=True,exist_ok=False)
    earlier=json.loads((src/"training.json").read_bytes())
    original=earlier["rows"]["active"]["history"]
    choices=[earlier["initial"]["choice"]]+[r["after"]["choice"] for r in original]
    ids=np.arange(SIZE)
    prefix=[]
    for trial in original:
        x=trial["input"]
        check(ask(x)==trial["observations"],"replay label")
        ids=update(ids,x,trial["label"])
        prefix.append(dict(input=x,label=trial["label"],after=encode_state(ids)))
        print("replay",len(ids),flush=True)
    singles=pool([1])
    many=pool([2,3,4])
    ids,first=phase(ids,singles)
    print("singles",len(ids),first["cost"],flush=True)
    ids,second=phase(ids,many)
    print("multiple",len(ids),second["cost"],flush=True)
    result=dict(plan=PLAN,width=SIZE,prefix=prefix,singles=first,multiple=second,trials={})
    for label,kind,code,seed in (
            [(f"step-{i}","inverse",decode(c),None) for i,c in enumerate(choices)]+
            [("binomial","binomial",None,None),("endpoints","endpoints",None,None)]+
            [(f"random-{seed:02}","random",None,seed) for seed in range(16)]):
        candidates=propose(kind,code,seed)
        inputs=new_pool(candidates,many)
        final,log=phase(ids,inputs)
        result["trials"][label]=dict(proposals=candidates,**log)
        print(label,len(inputs),len(final),log["cost"],flush=True)
        if label=="step-5":
            check(len(final)>0 and inputs,"no generated inputs")
            write(out/"selected.json",settings(final[0]))
            _,ordered=phase(ids,inputs,"fixed")
            result["ordered"]=ordered
            perm=[x["label"] for x in log["history"]]
            Random(int(PLAN,16)).shuffle(perm)
            shuffled=ids
            for event,value in zip(log["history"],perm,strict=True):
                if len(shuffled):
                    shuffled=update(shuffled,event["input"],value)
            result["permutation"]=dict(labels=perm,after=encode_state(shuffled))
            result["optimum"]=optimum(ids,inputs)
    repeat,trial=phase(ids,many)
    check(np.array_equal(ids,repeat),"second pass changed predictions")
    result["repeat"]=trial
    write(out/"history.json",result)
    if cost:
        write(cost,dict(cpu=process_time()-start,elapsed=perf_counter()-clock))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/scan"))
    p.add_argument("--out",type=Path,default=Path("build/scan-expanded"))
    p.add_argument("--cost",type=Path)
    opt=p.parse_args()
    train(opt.src,opt.out,opt.cost)
