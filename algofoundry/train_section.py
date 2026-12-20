"""Counterfactual proof-cost minimization with feedback controls and replay."""
from pathlib import Path
from hashlib import sha256
from math import pi,cos
from time import process_time,perf_counter
import argparse
import numpy as np
from .section_model import D,H,SHAPES,evaluate,encode,decode,derivatives,scaled,FEATURES
from .scan_search import save,read
from .scan import check
from .slice_data import SOURCE

BATCH=32
SEEDS=(101,211,307,401,503)
MODES=("learn","repeat","last","flat","broken","linear","blind","evolve","choice")
STEPS=256


def rng(tag):
    return np.random.default_rng(int.from_bytes(sha256((SOURCE+"/"+tag).encode()).digest(),"big"))


def initial(seed):
    r=rng(f"weights/{seed}")
    return dict(direct=np.zeros(D),matrix=r.normal(0,.25,(D,H)),bias=np.zeros(H),
                out=r.normal(0,.015,H))


def dataset(src,blind=False,validation=False):
    meta=read(src/"config.json")
    check(meta["source"]==SOURCE and meta["columns"]==list(FEATURES),"source features")
    records=[]
    for stage in range(3):
        for j in range(meta["count"]):
            if validation!=(j%8==7):
                continue
            row=read(src/f"{stage}-{j:03}.json")
            for z in row["examples"]:
                cost=[w[0]+w[2] for w in z["work"]]
                check(min(v for v,w in zip(cost,z["work"]) if w[-1])==min(cost),"censored winner")
                if min(cost)==max(cost):
                    continue
                records.append((stage,z,cost))
    n=len(records)
    max_size=7
    x=np.zeros((n,max_size,D))
    y=np.zeros((n,max_size))
    mask=np.zeros((n,max_size),dtype=bool)
    label=np.zeros(n,dtype=np.int64)
    for i,(stage,z,cost) in enumerate(records):
        a=len(z["free"])
        x[i,:a]=scaled(z["values"],blind)
        y[i,:a]=cost
        mask[i,:a]=True
        label[i]=stage
    return x,y,mask,label


def objective(w,x,cost,mask,loss_name="choice"):
    # Censored actions can lose, never win. Assign equal probability to
    # every option tied at the exact minimum for the classification term.
    batch=len(x)
    xx=x.reshape(-1,D)
    score,z=evaluate(w,xx)
    score=np.where(mask,score.reshape(cost.shape),-np.inf)
    score-=score.max(axis=1,keepdims=True)
    p=np.exp(score)
    divisor=p.sum(axis=1,keepdims=True)
    p/=divisor
    optimal=mask&(cost==np.where(mask,cost,np.inf).min(axis=1,keepdims=True))
    target=optimal/optimal.sum(axis=1,keepdims=True)
    loss=float((np.log(divisor[:,0])-(np.where(mask,score,0.)*target).sum(axis=1)).mean())
    error=(p-target)/batch
    if loss_name!="choice":
        minima=np.where(mask,cost,np.inf).min(axis=1,keepdims=True)
        gap=np.maximum(cost-minima,0.)
        # Truncated observations are lower bounds. This supplementary loss
        # only asks to avoid the observed excess, without imputing the tail.
        if loss_name=="log-cost":
            penalty=np.log1p(gap)/2
        elif loss_name=="excess":
            penalty=np.minimum(25.,gap/12.)
        elif loss_name=="relative":
            penalty=np.minimum(25.,3*gap/minima)
        elif loss_name=="severe":
            penalty=np.minimum(60.,gap/3.)
        else:
            raise ValueError("unknown loss")
        expected=(p*penalty).sum(axis=1,keepdims=True)
        error+=p*(penalty-expected)/batch
        loss+=float(expected.mean())
    grad=derivatives(w,xx,z,error.ravel())
    return loss,grad


def sequence(label,seed,mode,steps):
    r=rng(f"order/{seed}")
    stream=[]
    for stage in range(3):
        which=0 if mode=="repeat" else 2 if mode=="last" else stage
        current=(label==which).astype(float)
        prob=current/current.sum()
        if which and mode!="last":
            previous=(label<which).astype(float)
            prob=.7*prob+.3*previous/previous.sum()
        stream.append(r.choice(len(label),size=(steps,BATCH),p=prob))
    data=np.concatenate(stream)
    if mode=="flat":
        mix=rng(f"mix/{seed}")
        for j in range(steps):
            slots=np.arange(3)*steps+j
            data[slots]=data[mix.permutation(slots)]
    return data


def evaluate_cost(w,data):
    x,y,mask,_=data
    logits,_=evaluate(w,x.reshape(-1,D))
    chosen=np.argmax(np.where(mask,np.rint(1.e7*logits.reshape(y.shape)),-np.inf),axis=1)
    best=np.min(np.where(mask,y,np.inf),axis=1)
    score=y[np.arange(len(y)),chosen]
    return dict(right=int((score==best).sum()),total=len(y),capped=int(score.sum()),
                lower=int(best.sum()))


def fit(data,seed,mode,steps=STEPS,loss_name="choice"):
    x,y,mask,labels=data
    w=initial(seed)
    if mode=="linear":
        w["matrix"].fill(0.)
        w["out"].fill(0.)
    first={k:np.zeros_like(v) for k,v in w.items()}
    second={k:np.zeros_like(v) for k,v in w.items()}
    stream=sequence(labels,seed,mode,steps)
    corrupted=rng(f"broken/{seed}")
    noise=rng(f"mutation/{seed}")
    checkpoints={0:encode(w)}
    curve=[]
    if mode=="evolve":
        check(steps%16==0,"whole generations")
        for offset in range(0,3*steps,16):
            ids=stream[offset]
            local=x[ids],y[ids],mask[ids],labels[ids]
            generation=[]
            sigma=.008+.15*(1-(offset%steps)/steps)
            for i in range(16):
                child=w if not i else {k:a+noise.normal(0.,sigma,a.shape) for k,a in w.items()}
                result=evaluate_cost(child,local)
                generation.append((result["capped"],-result["right"],child))
            generation.sort(key=lambda z:z[:2])
            curve.append([entry[0] for entry in generation])
            w={key:np.mean([g[2][key] for g in generation[:4]],axis=0) for key in SHAPES}
            if (offset+16)%steps==0:
                checkpoints[offset+16]=encode(w)
    else:
        for t,batch in enumerate(stream,1):
            rate=.0015+.005*(1+cos(pi*((t-1)%steps)/steps))
            costs=y[batch]
            if mode=="broken":
                indices=np.argsort(corrupted.random(costs.shape)+2*(~mask[batch]),axis=1)
                costs=np.take_along_axis(costs,indices,axis=1)
            loss,grad=objective(w,x[batch],costs,mask[batch],loss_name)
            curve.append(loss)
            for name in w:
                first[name]=.9*first[name]+.1*grad[name]
                second[name]=.99*second[name]+.01*grad[name]**2
                w[name]-=rate*first[name]/(1-.9**t)/(np.sqrt(second[name]/(1-.99**t))+1.e-8)
            if t%steps==0:
                checkpoints[t]=encode(w)
    return dict(mode=mode,seed=seed,steps=steps,loss=loss_name,history=curve,checkpoints=checkpoints,
                order_digest=sha256((stream[::16] if mode=="evolve" else stream).tobytes()).hexdigest())


def main(src,out,cost,model,resume):
    cpu,wall=process_time(),perf_counter()
    out.mkdir(parents=True,exist_ok=resume)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
    inputs={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(src.glob("*.json"))}
    check(len(inputs)==193,"incomplete histories")
    fit_set={blind:dataset(src,blind) for blind in (False,True)}
    validation={blind:dataset(src,blind,True) for blind in (False,True)}
    save(out/"inputs.json",dict(files=inputs,source=SOURCE,training=np.bincount(fit_set[False][-1]).tolist(),
                                validation=np.bincount(validation[False][-1]).tolist(),
                                seeds=SEEDS,steps=STEPS,batch=BATCH,modes=MODES))
    if cost and not (cost/"setup.json").exists():
        save(cost/"setup.json",dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall))
    for seed in SEEDS:
        for mode in MODES:
            file=f"{mode}-{seed}.json"
            if resume and (out/file).exists() and (not cost or (cost/file).exists()):
                row=read(out/file)
                check(row["mode"]==mode and row["seed"]==seed and row["steps"]==STEPS and
                      str(3*STEPS) in row["checkpoints"],"partial fit")
                continue
            cpu,wall=process_time(),perf_counter()
            blind=mode=="blind"
            loss="choice" if mode in ("choice","evolve") else "severe"
            log=fit(fit_set[blind],seed,mode,loss_name=loss)
            training=process_time()-cpu
            log["development"]={s:evaluate_cost(decode(w),validation[blind])
                                for s,w in log["checkpoints"].items()}
            save(out/file,log)
            price=dict(training=training,cpu=process_time()-cpu,elapsed=perf_counter()-wall)
            if cost:
                save(cost/file,price)
            print(seed,mode,[x["right"] for x in log["development"].values()],
                  log["development"][3*STEPS],round(training,4),flush=True)
    if model:
        from safetensors.numpy import save as pack,load as unpack
        model.mkdir(parents=True,exist_ok=True)
        weights=read(out/"learn-101.json")["checkpoints"][str(3*STEPS)]
        raw=pack(decode(weights))
        check(encode(unpack(raw))==weights,"Safetensors export")
        path=model/"section.safetensors"
        if path.exists():
            check(path.read_bytes()==raw,"existing weights differ")
        else:
            path.write_bytes(raw)
        save(model/"section.json",dict(seed=101,source=SOURCE,weights=weights,steps=3*STEPS,
                                       sha256=sha256(raw).hexdigest(),blind=False,features=FEATURES))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/section-source"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--model",type=Path)
    p.add_argument("--resume",action="store_true")
    main(**vars(p.parse_args()))
