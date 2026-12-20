"""Train on exact failures from graph-module enumeration. No transfer tasks."""
from hashlib import sha256
from pathlib import Path
from math import cos,pi
from time import process_time,perf_counter
import argparse
import json
import numpy as np
from .guard import DIM,WIDTH,SHAPES,encode,forward,backward,quantize
from .guard_source import PLAN,histories,directions,digest
from .scan import check
from .scan_search import save,read

SEEDS=(101,211,307,401,503)
BATCH=64
STEPS=512
PRIMARY=("learn","last","repeat","flat","synthetic","linear","evolve","broken")
KINDS=PRIMARY+("intact","structure")


def seeded(tag):
    return np.random.default_rng(int.from_bytes(sha256((PLAN+"/"+tag).encode()).digest(),"big"))


def initialize(seed):
    rng=seeded("init-"+str(seed))
    return {"direct":np.eye(DIM),"in":rng.normal(0,.5,(DIM,WIDTH)),
            "out":rng.normal(0,.012,(WIDTH,DIM)),"gate":np.zeros((DIM,WIDTH))}


def source_data():
    traces=list(histories())
    rows=[]
    grids=np.zeros((21,DIM,21),dtype=np.float64)
    for r in range(2,21):
        grids[r,:,:r+1]=directions(r,DIM)
    for t in traces:
        for i,row in enumerate(t.moments):
            if t.work[i]>0 and t.correct[i]==0 and np.any(row):
                rows.append((t.k,t.r,t.depth[i],t.work[i],row))
    fields=[np.array(v) for v in zip(*rows)]
    return traces,(*fields,grids)


def objective(w,x,depth,g,temperature,targets=None):
    # Smooth support of the signed column hull. For exact support the
    # unconstrained minimizer is y minus its projection onto that hull.
    z,cache=forward(w,x,depth)
    y=x if targets is None else targets
    values=(z[:,None,:]@g).squeeze(1)
    logits=np.concatenate((values,-values),axis=1)/temperature
    peak=np.max(logits,axis=1,keepdims=True)
    weights=np.exp(logits-peak)
    norm=weights.sum(axis=1,keepdims=True)
    weights/=norm
    a,b=np.split(weights,2,axis=1)
    contact=(g@(a-b)[:,:,None]).squeeze(2)
    support=temperature*(peak+np.log(norm/logits.shape[1]))
    loss=float((np.sum(z*(.5*z-y),axis=1)+support[:,0]).mean())
    grad=backward(w,x,depth,cache,(z-y+contact)/len(y))
    return loss,grad


def update(w,m,v,grad,t,rate):
    for key in SHAPES:
        a=grad[key]
        m[key]=.9*m[key]+.1*a
        v[key]=.99*v[key]+.01*a*a
        w[key]-=rate*(m[key]/(1-.9**t))/(np.sqrt(v[key]/(1-.99**t))+1e-8)


def measure(traces,w):
    # Development report. Final tests must use exact integer guards.
    attempted=kept=before=0
    for t in traces:
        if not len(t.depth):
            kept+=t.leaves
            before+=t.leaves
            continue
        v=quantize(forward(w,t.moments,t.depth)[0])
        points=directions(t.r,DIM)
        lhs=np.abs(np.sum(t.moments*v,axis=1))
        rhs=np.max(np.abs(v@points),axis=1)
        prune=lhs>rhs+1.e-8
        check(not np.any(prune&(t.correct>0)),"spurious development rejection")
        killed=np.zeros(len(prune),dtype=bool)
        left=t.leaves
        for i,p in enumerate(t.parents):
            if p!=-1 and killed[p]:
                killed[i]=True
            else:
                attempted+=1
                if prune[i]:
                    killed[i]=True
                    left-=int(t.work[i])
        kept+=left
        before+=t.leaves
    return dict(leaves=before,remaining=kept,inspected=attempted)


def distribution(ks,work,stage,kind):
    low,high=((2,9),(10,12),(13,14))[stage]
    if kind=="repeat":
        low,high=2,9
    if kind=="last":
        low,high=13,14
    active=(ks>=low)&(ks<=high)
    old=ks<low
    freq=np.minimum(np.sqrt(work),8.)
    probability=active*freq
    probability=probability/probability.sum()
    if kind not in ("repeat","last") and old.any():
        back=old*freq
        probability=.70*probability+.30*back/back.sum()
    return probability


def rearrange(ks,work,seed,steps,kind):
    rng=seeded("stream-"+str(seed))
    rows=np.stack([rng.choice(len(ks),size=(steps,BATCH),
                   p=distribution(ks,work,i,"learn")) for i in range(3)])
    if kind=="flat":
        return seeded("shuffle-"+str(seed)).permutation(rows.ravel()).reshape(-1,BATCH)
    check(kind=="intact","unknown rearrangement")
    shuffle=seeded("batch-"+str(seed))
    for j in range(steps):
        rows[:,j]=rows[shuffle.permutation(3),j]
    return rows.reshape(-1,BATCH)


def fit(data,seed,kind,steps=256,monitor=None,reflection=False):
    ks,rs,depth,work,x,points=data
    w=initialize(seed)
    m={name:np.zeros_like(a) for name,a in w.items()}
    v={name:np.zeros_like(a) for name,a in w.items()}
    if kind=="linear":
        w["out"].fill(0.)
        w["in"].fill(0.)
    rng=seeded("stream-"+str(seed))
    flip=seeded("mirror-"+str(seed))
    corrupt=seeded("permutation-"+str(seed))
    checkpoints={0:encode(w)}
    if monitor:
        monitor(0,w)
    curve=[]
    sizes=[]
    synthetic=seeded("geometry-"+str(seed))
    stream=sha256()
    permuted=kind in ("flat","intact")
    if permuted:
        rows=rearrange(ks,work,seed,steps,kind)
    for stage in range(3):
        probability=distribution(ks,work,stage,kind)
        sizes.append(None if permuted or kind=="synthetic" else int((probability>0).sum()))
        for j in range(steps):
            t=1+stage*steps+j
            if kind=="synthetic":
                # No data from graph certificates, just the known support geometry.
                d=synthetic.integers(3,DIM+1,size=BATCH)
                r=synthetic.integers(6,21,size=BATCH)
                batch=synthetic.uniform(-1.,1.,size=(BATCH,DIM))*(np.arange(DIM)<d[:,None])
            else:
                chosen=rows[t-1] if permuted else rng.choice(len(x),size=BATCH,p=probability)
                d,r,batch=depth[chosen],rs[chosen],x[chosen]
                if kind=="structure":
                    batch=synthetic.uniform(-1.,1.,size=batch.shape)*(batch!=0)
            for a in (d,r,batch):
                stream.update(a.tobytes())
            temp=.006+.028*(1-j/steps)
            rate=.0015+.008*(1.+cos(pi*j/steps))/2.
            if reflection:
                batch[:,1::2]*=flip.choice([-1.,1.],size=(len(batch),1))
            target=batch[corrupt.permutation(len(batch))] if kind=="broken" else None
            loss,grad=objective(w,batch,d,points[r],temp,target)
            update(w,m,v,grad,t,rate)
            curve.append(loss)
            if j+1==steps or (stage==0 and j+1 in (16,64)):
                checkpoints[t]=encode(w)
                if monitor:
                    monitor(t,w)
    return dict(seed=seed,kind=kind,per_stage=steps,rows=sizes,loss=curve,stream=stream.hexdigest(),
                reflection=reflection,checkpoints=checkpoints)


def evolve(data,seed,kind="evolve",steps=256,monitor=None,reflection=False):
    """A population optimizer with the same network and proposal budget.

    The 16 contestants in each generation see one common minibatch. A
    generation costs 16*BATCH forward predictions. Rank first by number
    of qualifying margins, then by continuous separation score.
    """
    check(kind=="evolve" and steps%16==0,"whole generations required")
    ks,rs,depth,work,x,points=data
    w=initialize(seed)
    checkpoints={0:encode(w)}
    if monitor:
        monitor(0,w)
    rng=seeded("stream-"+str(seed))
    noise=seeded("evolve-"+str(seed))
    flip=seeded("mirror-"+str(seed))
    costs=[]
    stream=sha256()
    for stage in range(3):
        prob=distribution(ks,work,stage,"learn")
        for j in range(steps//16):
            ids=rng.choice(len(x),size=BATCH,p=prob)
            y=x[ids]
            if reflection:
                y[:,1::2]*=flip.choice([-1.,1.],size=(len(y),1))
            depth_id=depth[ids]
            grid=points[rs[ids]]
            for a in (depth_id,rs[ids],y):
                stream.update(a.tobytes())
            contestants=[]
            for b in range(16):
                if b==0:
                    child=w
                else:
                    sigma=.005+.08*(1.-j/(steps//16))
                    child={k:v+noise.normal(0,sigma,v.shape) for k,v in w.items()}
                raw,_=forward(child,y,depth_id)
                v=quantize(raw)
                score=np.abs(np.sum(v*y,axis=1))-np.max(np.abs((v[:,None,:]@grid)[:,0,:]),axis=1)
                contestants.append((int(np.sum(score>1.e-8)),float(np.tanh(score/24.).mean()),child))
            contestants.sort(key=lambda z:(z[0],z[1]),reverse=True)
            elite=contestants[:4]
            costs.append([c[0] for c in contestants])
            w={k:np.mean([c[2][k] for c in elite],axis=0) for k in SHAPES}
            t=stage*steps+16*(j+1)
            if t in (16,64) or t%steps==0:
                checkpoints[t]=encode(w)
                if monitor:
                    monitor(t,w)
    return dict(seed=seed,kind="evolve",per_stage=steps,reflection=reflection,
                generations=costs,stream=stream.hexdigest(),checkpoints=checkpoints)


def export(out,dst):
    from safetensors.numpy import save as pack,load as unpack
    from .guard import decode
    dst.mkdir(exist_ok=True,parents=True)
    trial=read(out/"learn-101.json")
    weights=trial["checkpoints"][str(3*STEPS)]
    params=decode(weights)
    raw=pack(params)
    path=dst/"guard.safetensors"
    if path.exists():
        check(path.read_bytes()==raw,"different binary export")
    else:
        path.write_bytes(raw)
    check(encode(unpack(path.read_bytes()))==weights,"interoperability")
    save(dst/"guard.json",dict(weights=weights,seed=101,steps=3*STEPS,
                               source=PLAN,sha256=sha256(raw).hexdigest()))


def train(out,cost,dst,resume=False):
    when,start=perf_counter(),process_time()
    out.mkdir(parents=True,exist_ok=resume)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
    traces,data=source_data()
    report=dict(plan=PLAN,seeds=SEEDS,batch=BATCH,steps=STEPS,kinds=PRIMARY,
                source=sha256(Path("results/scan-bound.json").read_bytes()).hexdigest(),
                traces=[digest(t) for t in traces],examples=len(data[0]),
                depths=np.bincount(data[2]).tolist())
    save(out/"source.json",report)
    save(out/"controls.json",dict(kinds=KINDS,additional=["intact","structure"]))
    if cost and not (cost/"source.json").exists():
        save(cost/"source.json",dict(cpu=process_time()-start,elapsed=perf_counter()-when))
    print("examples",report["examples"],"by depth",report["depths"],flush=True)
    for seed in SEEDS:
        for kind in KINDS:
            name=f"{kind}-{seed}.json"
            if resume and (out/name).exists() and (not cost or (cost/name).exists()):
                log=read(out/name)
                check(log["kind"]==kind and log["seed"]==seed and
                      log["per_stage"]==STEPS and str(3*STEPS) in log["checkpoints"],"partial trial")
                continue
            when,start=perf_counter(),process_time()
            history=(evolve if kind=="evolve" else fit)(data,seed,kind,STEPS)
            fit_cpu,fit_elapsed=process_time()-start,perf_counter()-when
            from .guard import decode
            history["development"]=measure(traces,decode(history["checkpoints"][3*STEPS]))
            save(out/name,history)
            if cost:
                save(cost/name,dict(training_cpu=fit_cpu,training_elapsed=fit_elapsed,
                                    cpu=process_time()-start,elapsed=perf_counter()-when))
            print(seed,kind,history["development"]["remaining"],round(fit_cpu,4),flush=True)
    if dst:
        export(out,dst)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pilot",action="store_true")
    p.add_argument("--steps",type=int,default=256,help="source-only pilot")
    p.add_argument("--out",type=Path)
    p.add_argument("--cost",type=Path)
    p.add_argument("--model",type=Path)
    p.add_argument("--resume",action="store_true")
    o=p.parse_args()
    if o.pilot:
        traces,data=source_data()
        print("training",len(data[0]),"depth counts",np.bincount(data[2]),flush=True)
        for mode in KINDS:
            start=process_time()
            def log(t,w):
                print(mode,t,measure(traces,w),flush=True)
            (evolve if mode=="evolve" else fit)(data,101,mode,o.steps,log)
            print("CPU",process_time()-start,flush=True)
    elif o.out:
        train(o.out,o.cost,o.model,o.resume)
    else:
        p.error("use --pilot or supply --out for the complete study")
