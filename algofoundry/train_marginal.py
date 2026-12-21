"""Matched curricula for a shared law of unresolved reading errors."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter,process_time
import argparse
import numpy as np
from safetensors.numpy import save as pack,load as unpack_weights

from .marginal import Batch,INPUTS,initialize,encode,decode,train
from .marginal_source import unpack
from .scan import check
from .scan_search import read,save

SOURCE="935408a47b50c0526bbf19ae492c543c9d0b1404"
SEEDS=(101,211,307,401,503)
MODES=("learn","broken","repeat","last","reverse","flat","no_next","no_phase",
       "uniform","forced","excess","evolve")
STEPS=96
BATCH=6
GROUPS=(("derivative",),("forecast","block"),("change","missing"))


def random_seed(tag):
    return int.from_bytes(sha256((SOURCE+"/marginal/"+tag).encode()).digest(),"big")


def groups(src,cache):
    manifest=read(src/"inputs.json")
    check(manifest==read(cache/"inputs.json"),"unmatched source and cache")
    records={}
    blocks=[[] for _ in GROUPS]
    for k in sorted(manifest["inputs"]):
        path=src/(k+".json")
        d=read(path)
        check(d["key"]==k and d["bits"] is not None,"invalid source")
        x,m=unpack(d,cache)
        index=next(i for i,tags in enumerate(GROUPS) if d["spec"]["family"] in tags)
        blocks[index].append((d,x))
        records[k]=sha256(path.read_bytes()).hexdigest()
    check([len(v) for v in blocks]==[192,60,210],"source count")
    return blocks,records


def partition(data,seed):
    rng=np.random.default_rng(random_seed(f"partition/{seed}"))
    chunks={}
    order=[]
    for stage,collection in enumerate(data):
        tiles=rng.permutation(len(collection)).reshape(-1,BATCH)
        for i,ids in enumerate(tiles):
            chunks[stage,i]=[collection[j] for j in ids]
        stream=[]
        while len(stream)<STEPS:
            stream.extend((stage,k) for k in rng.permutation(len(tiles)).tolist())
        order.append(stream[:STEPS])
    return chunks,order


def schedule(order,mode,seed):
    sequence=[list(z) for z in order]
    if mode in ("repeat","last"):
        sequence=[sequence[0 if mode=="repeat" else -1]]*3
    if mode=="reverse":
        sequence.reverse()
    if mode=="flat":
        rng=np.random.default_rng(random_seed(f"shuffle/{seed}"))
        for j in range(STEPS):
            for i,k in enumerate(rng.permutation(3)):
                sequence[i][j]=order[k][j]
    return sum(sequence,[])


def evolution(w,batches,order,seed):
    rng=np.random.default_rng(random_seed(f"evolve/{seed}"))
    for i in range(0,len(order),8):
        j=order[i]
        batch=batches[j]
        tests=[]
        for _ in range(4):
            perturbation={k:rng.normal(0,.18,v.shape) for k,v in w.items()}
            for sign in (-1,1):
                trial={k:v+sign*perturbation[k] for k,v in w.items()}
                tests.append((batch.objective(trial,False),trial))
        tests.sort(key=lambda item:item[0])
        for k in w:
            w[k]=.2*w[k]+.4*(tests[0][1][k]+tests[1][1][k])
        yield j,round(sum(v for v,t in tests)/8,11),8*len(batch.x),8*len(batch.labels)


def fit(data,seed,mode):
    chunks,path=partition(data,seed)
    blocks={k:Batch.build(rows,mode,random_seed(f"break/{seed}/{k}")) for k,rows in chunks.items()}
    w=initialize(random_seed(f"initial/{seed}"))
    checkpoints={0:encode(w)}
    order=schedule(path,mode,seed)
    if mode=="evolve":
        work=evolution(w,blocks,order,seed)
        stride=8
    else:
        work=train(w,blocks,order)
        stride=1
    history=[]
    for j,(index,objective,sites,branches) in enumerate(work,1):
        history.append([*index,objective,sites,branches])
        if j*stride%STEPS==0:
            checkpoints[j*stride]=encode(w)
    check(len(history)*stride==3*STEPS and len(checkpoints)==4,"incomplete updates")
    return dict(seed=seed,mode=mode,steps=STEPS,history=history,checkpoints=checkpoints,
                batches=[dict(stage=int(stage),tile=int(tile),cases=[d["key"] for d,x in rows])
                         for (stage,tile),rows in chunks.items()],
                sites=sum(r[-2] for r in history),branches=sum(r[-1] for r in history))


def export(out,model):
    fit=read(out/"learn-101.json")
    weights=fit["checkpoints"][str(3*STEPS)]
    model.mkdir(exist_ok=True,parents=True)
    raw=pack(decode(weights))
    target=model/"marginal.safetensors"
    if target.exists():
        check(target.read_bytes()==raw,"changed deployment")
    else:
        with target.open("xb") as f:
            f.write(raw)
    check(encode(unpack_weights(target.read_bytes()))==weights,"binary export")
    save(model/"marginal.json",dict(source=SOURCE,seed=101,updates=3*STEPS,features=INPUTS,
                                    weights=weights,sha256=sha256(raw).hexdigest()))


def run(src,cache,out,cost=None,model=None,resume=False):
    start=process_time(),perf_counter()
    data,records=groups(src,cache)
    names=("marginal_source","marginal","train_marginal","adjacent_model","adjacent_signals",
           "adjacent","adjacent_data","round_space","rounding")
    meta=dict(source=SOURCE,records=records,steps=STEPS,seeds=SEEDS,modes=MODES,
              files={v:sha256(Path("algofoundry",v+".py").read_bytes()).hexdigest() for v in names})
    for dest in (out,cost):
        if dest:
            dest.mkdir(parents=True,exist_ok=resume)
            save(dest/"inputs.json",meta)
    if cost and not (cost/"setup.json").exists():
        save(cost/"setup.json",dict(cpu=process_time()-start[0],wall=perf_counter()-start[1]))
    for mode in MODES:
        for seed in SEEDS:
            file=f"{mode}-{seed}.json"
            if resume and (out/file).exists() and (not cost or (cost/file).exists()):
                d=read(out/file)
                check(d["seed"]==seed and d["mode"]==mode,"wrong stored fit")
                continue
            before=process_time(),perf_counter()
            d=fit(data,seed,mode)
            save(out/file,d)
            cpu=process_time()-before[0]
            if cost:
                save(cost/file,dict(cpu=cpu,wall=perf_counter()-before[1]))
            print(mode,seed,d["sites"],d["branches"],round(cpu,4),flush=True)
    if model:
        export(out,model)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--model",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
