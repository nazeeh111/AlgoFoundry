"""Recover source histories, sample streams, the first 16 updates and public model."""
import argparse
from hashlib import sha256
from math import cos,pi
from pathlib import Path
import runpy
import numpy as np
from safetensors.numpy import load_file

audit=runpy.run_path(str(Path(__file__).with_name("guard_panel.py")))
check,read=audit["check"],audit["read"]
PLAN="e251ec9c15cf22c3fc8a2abfcaf889e6c038b9d5"
test=audit["test"]


def recover(source):
    examples=[]
    info=[]
    for k in range(2,15):
        for proof in read(source)["entries"][str(k)]["proof"]:
            if "columns" not in proof:
                continue
            r=proof["r"]
            cols=proof["columns"]
            n=len(cols)
            budget=proof["ceiling"]-2*r
            levels=[budget*r**i for i in range(n)]
            rows=[]
            def visit(point,started,index,parent):
                if index==n:
                    x=point[n:n+r+1]
                    nonzero=sum(a*i**k for i,a in enumerate(x))
                    left=sum(i*a for i,a in enumerate(x) if a>0)
                    right=sum((r-i)*a for i,a in enumerate(x) if a>0)
                    return 1,int(nonzero!=0 and 4*max(left,right)<=r*budget)
                a=point[index]
                b=cols[index][index]
                low,rem=divmod(-levels[index]-a,b)
                low+=int(rem!=0)
                high=(levels[index]-a)//b
                if not started:
                    low=max(0,low)
                if index>=2:
                    row=[[point[j]/levels[j] for j in range(index)]+[0.]*(6-index),
                         index,parent,0,0]
                    parent=len(rows)
                    rows.append(row)
                count=good=0
                for t in range(low,high+1):
                    new=[u+t*v for u,v in zip(point,cols[index])]
                    q,m=visit(new,started or t!=0,index+1,parent)
                    count+=q
                    good+=m
                if index>=2:
                    row[3:]=count,good
                return count,good
            leaves,success=visit([0]*len(cols[0]),False,0,-1)
            check((leaves,success)==(proof["leaves"],proof["accepted"]),"changed source proof")
            digest=sha256()
            for field in zip(*rows):
                digest.update(np.array(field).tobytes())
            pos=sum(z[-1]>0 for z in rows)
            train=0
            for x,d,_,work,ok in rows:
                if work and not ok:
                    train+=1
                    if any(x):
                        examples.append((k,r,d,work,x))
            info.append(dict(k=k,r=r,prefixes=len(rows),leaves=leaves,can_train=train,
                             valid_prefixes=pos,sha256=digest.hexdigest()))
    return info,tuple(np.array(field) for field in zip(*examples))


def rng(tag):
    return np.random.default_rng(int(sha256((PLAN+"/"+tag).encode()).hexdigest(),16))


def draws(examples,seed,kind):
    k,r,d,work,x=examples
    std=rng("stream-"+str(seed))
    geometry=rng("geometry-"+str(seed))
    if kind=="synthetic":
        for _ in range(1536):
            depth=geometry.integers(3,7,size=64)
            size=geometry.integers(6,21,size=64)
            batch=geometry.uniform(-1.,1.,(64,6))
            batch*=np.arange(6)<depth[:,None]
            # Preserve signed zeros in the published byte-level stream.
            yield depth,size,batch
        return
    def frequencies(mask):
        weights=np.where(mask,np.minimum(np.sqrt(work),8.),0.)
        return weights/weights.sum()
    blocks=[]
    for i in range(3):
        level={"last":2,"repeat":0}.get(kind,i)
        first,stop=((2,10),(10,13),(13,15))[level]
        prob=frequencies((k>=first)&(k<stop))
        if level and kind!="last":
            # Match the specified floating sampling convention.
            prev=(k<first)*np.minimum(8.,np.sqrt(work))
            prob=.70*prob+.30*prev/prev.sum()
        blocks.append(std.choice(len(x),size=(32 if kind=="evolve" else 512,64),p=prob))
    groups=np.array(blocks)
    if kind=="intact":
        shuffle=rng("batch-"+str(seed))
        for j in range(512):
            groups[:,j]=np.take(groups[:,j],shuffle.permutation(3),axis=0)
            check(sorted(a.tobytes() for a in groups[:,j])==
                  sorted(v[j].tobytes() for v in blocks),"batch membership changed")
    if kind=="flat":
        perm=rng("shuffle-"+str(seed)).permutation(groups.size)
        groups=groups.ravel()[perm]
    for ids in groups.reshape(-1,64):
        batch=x[ids]
        if kind=="structure":
            batch=geometry.uniform(-1.,1.,batch.shape)*(batch!=0)
        yield d[ids],r[ids],batch


def prefix(saved,examples,seed):
    # Independent graph of operations using explicit contractions and
    # grouped gate derivatives. No differentiation package or optimizer.
    stream=rng("init-"+str(seed))
    w={"direct":np.identity(6),"in":stream.normal(0,.5,(6,24)),
       "out":stream.normal(0,.012,(24,6)),"gate":np.zeros((6,24))}
    check(all(w[k].tolist()==saved["checkpoints"]["0"][k] for k in w),"initial state")
    mu={k:np.zeros_like(v) for k,v in w.items()}
    second={k:np.zeros_like(v) for k,v in w.items()}
    grid=np.zeros((21,6,21))
    for r in range(2,21):
        for j in range(6):
            grid[r,j,:r+1]=[test(i,r,j)/r**j for i in range(r+1)]
    for epoch,(d,r,x) in enumerate(draws(examples,seed,"learn")):
        if epoch==16:
            break
        gate=np.tanh(w["gate"])
        y=np.tanh(x@w["in"])
        at=y*(1+gate[d-1])
        valid=np.arange(6)<d[:,None]
        z=(x@w["direct"]+at@w["out"])*valid
        g=np.concatenate((grid[r],-grid[r]),axis=2)
        tau=.034-.028*epoch/512
        score=np.einsum("ia,iab->ib",z,g)/tau
        m=score.max(axis=1)
        a=np.exp(score-m[:,None])
        loss=(np.sum(.5*z*z-z*x,axis=1)+tau*(m+np.log(a.mean(axis=1)))).mean()
        check(abs(loss-saved["loss"][epoch])<1.e-10,"loss differs")
        prob=a/a.sum(axis=1)[:,None]
        dz=(z-x+np.einsum("iab,ib->ia",g,prob))*valid/64
        signal=dz@w["out"].T
        dg=np.stack([np.sum((signal*y)[d==j+1],axis=0) for j in range(6)])*(1-gate**2)
        grads={"direct":x.T@dz,"in":x.T@(signal*(1+gate[d-1])*(1-y*y)),
               "gate":dg,"out":at.T@dz}
        for k,grad in grads.items():
            mu[k]=mu[k]*.9+.1*grad
            second[k]=.99*second[k]+.01*grad**2
            rate=.0015+.004*(1+cos(epoch*pi/512))
            w[k]-=rate*mu[k]/(1.-.9**(epoch+1))/(np.sqrt(second[k]/(1-.99**(epoch+1)))+1.e-8)
    for k in w:
        check(np.allclose(w[k],saved["checkpoints"]["16"][k],rtol=0,atol=2.e-8),"updated weights")


def verify(src,model):
    source=Path("results/scan-bound.json")
    data=read(src/"source.json")
    check(data["plan"]==PLAN and data["source"]==audit["digest"](source),"source")
    info,examples=recover(source)
    check(data["traces"]==info and len(examples[0])==data["examples"]==4163,"history mismatch")
    kinds=read(src/"controls.json")["kinds"]
    check(set(kinds)==set(audit["NAMES"]),"controls")
    for seed in audit["SEEDS"]:
        for kind in kinds:
            row=read(src/f"{kind}-{seed}.json")
            check(row["kind"]==kind and row["seed"]==seed and row["per_stage"]==512 and
                  not row["reflection"] and set(row["checkpoints"])==
                  set(map(str,(0,16,64,512,1024,1536))),"schedule")
            check(len(row["generations"] if kind=="evolve" else row["loss"])==
                  (96 if kind=="evolve" else 1536),"missing updates")
            h=sha256()
            for d,r,x in draws(examples,seed,kind):
                for v in (d,r,x):
                    h.update(v.tobytes())
            check(h.hexdigest()==row["stream"],f"sample assignment {seed}/{kind}")
            if kind=="learn":
                prefix(row,examples,seed)
        print("checked source streams and first 16 updates",seed,flush=True)
    published=read(model/"guard.json")
    path=model/"guard.safetensors"
    check(audit["digest"](path)==published["sha256"] and
          published["weights"]==read(src/"learn-101.json")["checkpoints"]["1536"] and
          published["weights"]=={k:a.tolist() for k,a in load_file(path).items()},"model differs")
    print("50 trials, 468 released weights verified")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/guard-fit"))
    p.add_argument("--model",type=Path,default=Path("model"))
    verify(**vars(p.parse_args()))
