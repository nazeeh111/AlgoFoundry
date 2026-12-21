"""Terminal-cost learning over exact conditional rounding diagrams."""
from dataclasses import asdict
from pathlib import Path
from hashlib import sha256
from time import process_time,perf_counter
from math import cos,pi
import argparse
import json
import numpy as np
from safetensors.numpy import save as pack,load as unpack

from .round_model import Batch,start,encode,decode,FEATURES,BASE,COUPLING
from .round_source import SOURCE,code_files,cached,experiment,KINDS
from .scan import check
from .scan_search import read,save


SEEDS=(101,211,307,401,503)
MODES=("learn","repeat","last","flat","reverse","broken","linear","unary","coupling",
       "blind","fail","excess","evolve")
DEFAULT_STEPS=96


def identity(tag):
    return int.from_bytes(sha256((SOURCE+"/"+tag).encode("ascii")).digest(),"big")


def load_sets(src,cache,number):
    check(number>=4 and number%4==0,"training count must be a positive multiple of four")
    meta=read(src/"inputs.json")
    check(meta==dict(stages=list(KINDS),files=code_files(),source=SOURCE) and
          read(cache/"inputs.json")==meta,"wrong derivative experiment")
    groups=[]
    dossier={}
    for stage in range(3):
        pool=[]
        for begin in range(0,number,4):
            group=[]
            for j in range(begin,begin+4):
                key,spec=experiment(stage,j)
                path=src/(key+".json")
                data=read(path)
                check(data["name"]==key and data["spec"]==json.loads(
                      json.dumps(asdict(spec))),"training grid changed")
                records=cached(data,cache/(key+".z"))
                check(len(records)==3,"wrong number of gains")
                group.extend(g for g in records if g.root>=0)
                dossier[path.name]=sha256(path.read_bytes()).hexdigest()
            check(group,"no choices in training batch")
            pool.append(group)
        groups.append(pool)
    return groups,dossier


def materialize(groups,mode,seed):
    inputs=mode if mode in ("unary","coupling","blind") else "all"
    loss=mode if mode in ("excess","fail") else "mix"
    result={}
    for i,items in enumerate(groups):
        for j,trials in enumerate(items):
            scramble=identity(f"scramble/{seed}/{i}/{j}") if mode=="broken" else None
            result[i,j]=Batch(trials,loss,scramble,inputs)
    return result


def schedule(seed,mode,steps,nb):
    rng=np.random.default_rng(identity(f"schedule/{seed}"))
    # Mirror each 4th update into an earlier stage, balanced across groups.
    rows=[]
    for a in range(3):
        block=[]
        for j in range(steps):
            if j%nb==0:
                order=rng.permutation(nb)
            idx=int(order[j%nb])
            source=int(rng.integers(a)) if a and j%4==3 else a
            if mode=="repeat":
                source=0
            elif mode=="last":
                source=2
            block.append((source,idx))
        rows.append(block)
    if mode=="flat":
        mix=np.random.default_rng(identity(f"flat/{seed}"))
        for j in range(steps):
            before=[stage[j] for stage in rows]
            for a,target in enumerate(mix.permutation(3)):
                rows[a][j]=before[target]
    if mode=="reverse":
        rows.reverse()
    return sum(rows,[])


def initial(seed,mode):
    w=start(identity(f"weights/{seed}"),mode=="linear")
    if mode in ("unary","coupling","blind"):
        if mode=="blind":
            indices=slice(7,10)
        else:
            indices=slice(len(BASE)+(len(COUPLING) if mode=="coupling" else 0),None)
        w["matrix"][indices]=0.
    return w


def evolution(w,batch,rng,rate):
    tests=[]
    for _ in range(4):
        noise={k:rng.normal(size=a.shape) for k,a in w.items()}
        for sign in (-1.,1.):
            trial={k:v+sign*noise[k]*.05 for k,v in w.items()}
            tests.append((batch.objective(trial,False),trial))
    best=sorted(tests,key=lambda row:row[0])
    for k,v in w.items():
        v+=rate*((best[0][1][k]+best[1][1][k])*.5-v)
    return float(sum(a for a,_ in tests)/len(tests))


def learn(data,mode,seed,steps=DEFAULT_STEPS,initial_rate=.025):
    check(mode in MODES and steps>=8 and steps%8==0,"training schedule")
    nb=len(data)//3
    stream=schedule(seed,mode,steps,nb)
    w=initial(seed,mode)
    rng=np.random.default_rng(identity(f"population/{seed}"))
    checkpoints={"0":encode(w)}
    avg={k:np.zeros_like(v) for k,v in w.items()}
    square={k:np.zeros_like(v) for k,v in w.items()}
    log=[]
    cost=signals=0
    stride=8 if mode=="evolve" else 1
    for i in range(0,len(stream),stride):
        key=stream[i if stride==1 else i+int(rng.integers(stride))]
        batch=data[key]
        cost+=len(batch.x)*stride
        signals+=batch.cases*stride
        phase=(i%steps)/steps
        rate=initial_rate*(.6+.4*cos(pi*phase))
        if mode=="evolve":
            loss=evolution(w,batch,rng,min(1.,rate*32))
        else:
            loss,g=batch.objective(w)
            for k,p in w.items():
                avg[k]=.9*avg[k]+.1*g[k]
                square[k]=.999*square[k]+.001*g[k]**2
                p-=rate*(avg[k]/(1-.9**(i+1)))/(np.sqrt(square[k]/(1-.999**(i+1)))+1.e-8)
        check(np.isfinite(loss),"invalid policy update")
        log.append([*key,round(loss,10),len(batch.x),batch.cases])
        if (i+stride)%steps==0:
            checkpoints[str(i+stride)]=encode(w)
    return dict(seed=seed,mode=mode,history=log,steps=steps,rate=initial_rate,
                actions=cost,episodes=signals,checkpoints=checkpoints)


def export(dest,fit):
    dest.mkdir(exist_ok=True,parents=True)
    row=read(fit/"learn-101.json")
    steps=row["steps"]*3
    w=row["checkpoints"][str(steps)]
    raw=pack(decode(w))
    check(encode(unpack(raw))==w,"tensor mismatch")
    path=dest/"round.safetensors"
    if path.exists():
        check(path.read_bytes()==raw,"other released tensor file")
    else:
        with path.open("xb") as f:
            f.write(raw)
    save(dest/"round.json",dict(seed=101,updates=steps,source=SOURCE,
                 weights=w,features=FEATURES,sha256=sha256(raw).hexdigest()))


def run(src,cache,number,out,steps=DEFAULT_STEPS,cost=None,model=None,
        modes=MODES,seeds=SEEDS,resume=False):
    cpu,wall=process_time(),perf_counter()
    groups,dossier=load_sets(src,cache,number)
    paths=["algofoundry/round_model.py","algofoundry/train_round.py"]
    files={name:sha256(Path(name).read_bytes()).hexdigest() for name in paths}
    info=dict(source=SOURCE,files=files,records=dossier,number=number,steps=steps,
              modes=modes,seeds=seeds)
    out.mkdir(parents=True,exist_ok=resume)
    save(out/"inputs.json",info)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
    prepared=materialize(groups,"learn",None)
    if cost and not (cost/"setup.json").exists():
        save(cost/"setup.json",dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall))
    print("Packed",sum(z.cases for z in prepared.values()),"informative episodes",
          sum(len(z.x) for z in prepared.values()),"actions",flush=True)
    for mode in modes:
        for seed in seeds:
            file=f"{mode}-{seed}.json"
            if resume and (out/file).exists() and (not cost or (cost/file).exists()):
                d=read(out/file)
                check((d["mode"],d["seed"],d["steps"])==(mode,seed,steps),"stored training labels")
                continue
            cpu,wall=process_time(),perf_counter()
            data=materialize(groups,mode,seed) if mode in (
                "broken","unary","coupling","blind","fail","excess") else prepared
            log=learn(data,mode,seed,steps)
            save(out/file,log)
            price=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall)
            if cost and not (cost/file).exists():
                save(cost/file,price)
            print(mode,seed,log["actions"],round(price["cpu"],4),flush=True)
    if model:
        export(model,out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--number",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--model",type=Path)
    p.add_argument("--steps",type=int,default=DEFAULT_STEPS)
    p.add_argument("--seeds",type=int,nargs="+",default=SEEDS)
    p.add_argument("--modes",choices=MODES,nargs="+",default=MODES)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
