"""Frozen compact-block transfer experiment, with exact action histories."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from time import perf_counter,process_time
import argparse
import zlib
import numpy as np
from .scan import check
from .scan_search import save,read
from .period_search import random,build,decode as inverse
from .period_policy import library,work_inputs,I,run as run_fixed
from .period_rl import (A,LEVELS,ACTIONS,decode,predict,policy,engine,Q)
from .period_fit import STEPS,SEEDS,MODES
from .periodic import verify_lifts,peak_moments

PRIMES=(37,41,43,47,53,59,61,67)
REPRESENTATIONS=("affine","permuted")
STARTS=6
MULTIPLE=3
FIXED=ACTIONS+("adaptive","uniform","exact","switch")


def state_mixture(row,w):
    hist=np.zeros(LEVELS*4,dtype=np.int64)
    for entry in row["history"]:
        x=np.frombuffer(zlib.decompress(b64decode(entry["decisions"])),dtype="<i2")
        hist+=np.bincount(x[x>=0]//A,minlength=len(hist))
    prob=predict(w)[0]
    return np.broadcast_to(np.average(prob,axis=0,weights=hist),prob.shape).copy()


def bank(src):
    methods={label:label for label in FIXED}
    for seed in SEEDS:
        for mode in MODES:
            row=read(src/f"{mode}-{seed}.json")
            check(row["seed"]==seed and row["mode"]==mode and row["steps"]==STEPS,
                  "incorrect training record")
            stages=range(4) if mode=="learn" else (3,)
            for j in stages:
                w=decode(row["checkpoints"][str(j*STEPS)])
                name=f"{mode}-{j*STEPS}-{seed}" if mode=="learn" else f"{mode}-{seed}"
                methods[name]=predict(w)[0]
            if mode=="learn":
                methods[f"static-{seed}"]=state_mixture(row,w)
        model=read(src/f"inverse-{seed}.json")
        methods[f"inverse-{seed}"]=inverse(model["checkpoints"][str(3*STEPS)])
    check(np.array_equal(predict(decode(read("model/period.json")["weights"]))[0],
                         methods["learn-384-101"]),"deployed policy mismatch")
    return methods


def cases(seed):
    for p in PRIMES:
        for family in REPRESENTATIONS:
            key=f"{family}-{p}"
            perm=np.arange(p,dtype=I)
            if family=="permuted":
                perm=random(seed+"/"+key+"/permutation").permutation(perm)
            yield key,p,perm


def manifest(seed,src,methods):
    check(len(seed)==40 and set(seed)<=set("0123456789abcdef"),"expected freeze identifier")
    files=[f"algofoundry/{x}.py" for x in ("periodic","period_search","period_trial","period_fit",
          "train_period","period_rl","period_policy","scan","scan_search")]
    files+=["kernels/period.cpp","model/period.safetensors","model/period.json",
            "docs/periodic-plan.md","docs/period-freeze.md"]
    return dict(seed=seed,files={name:sha256(Path(name).read_bytes()).hexdigest() for name in files},
                fitted={f.name:sha256(f.read_bytes()).hexdigest() for f in sorted(src.glob("*.json"))},
                inputs=[k for k,_,_ in cases(seed)],methods=list(methods),
                starts=STARTS,multiple=MULTIPLE)


def rollout(pool,actor,start,ties,draws):
    # All arms except inverse and adaptive variants use the identical table executor.
    if isinstance(actor,dict) or isinstance(actor,str) and actor=="adaptive":
        obj,price=run_fixed(pool.fn,pool.space,actor,start,ties)
        return obj,price
    t0=process_time()
    if isinstance(actor,str):
        if actor=="uniform":
            probs=np.full((4*LEVELS,A),1./A)
        elif actor=="switch":
            # Alternate ordinary steepest descent and smaller movement penalty
            # on non-improving stretches, with a random kick after five failures.
            probs=np.tile(np.eye(A)[[4,3,3,0]],(LEVELS,1))
        else:
            idx=4 if actor=="exact" else ACTIONS.index(actor)
            probs=np.tile(np.eye(A)[idx],(LEVELS*4,1))
    else:
        probs=actor
    cdf=policy(probs)
    if isinstance(actor,str) and actor=="exact":
        d=pool.space.p//2-1
        original=pool.mat[4].copy()
        pool.mat[4]=(d+1)*np.eye(d,dtype=I)-1
    built=process_time()
    try:
        logs,prepared=pool.run(start,ties,cdf,draws)
    finally:
        if isinstance(actor,str) and actor=="exact":
            pool.mat[4]=original
    finish=process_time()
    records=[]
    for path,x in zip(logs,start):
        active=path[path[:,0]>=0]
        state=x.copy()
        for step in active[:-1]:
            a,b=divmod(int(step[1]),len(state))
            state[a]=b
        values=pool.space.residual(state)
        e=int(len(values)*(values@values)-values.sum()**2)
        check(active[-1,0]==e and (not e or len(active)==ties.shape[1]+1),"invalid output")
        if not e:
            check(pool.space.witness(state) is not None,"certificate mismatch")
        records.append(dict(path=active.tolist(),final=state.tolist(),success=e==0,
                            minimum=int(active[:,0].min()),iterations=len(active)-1))
    result=dict(trials=records,matrices=prepared,compiled=sha256(cdf.tobytes()).hexdigest())
    return result,dict(compile=built-t0,kernel=finish-built,validation=process_time()-finish)


def example(problem,methods):
    available=[]
    for method,report in methods.items():
        for case,trial in enumerate(report["trials"]):
            if trial["success"]:
                available.append((trial["iterations"],method,case))
    if not available:
        return None
    choices={}
    for label in ("learn-384-101","learn","control","any"):
        valid=[item for item in available if label=="any" or
               label=="learn" and item[1].startswith("learn-384-") or
               label=="control" and item[1] in FIXED or label==item[1]]
        if valid:
            n,name,case=min(valid)
            intercepts=methods[name]["trials"][case]["final"]
            rows=problem.representatives(intercepts)
            powers=verify_lifts(rows,problem.p,True)
            choices[label]=dict(iterations=n,name=name,case=case,intercepts=intercepts,
                                rows=rows,powers=powers,moments=peak_moments(problem.p,powers))
    return choices


def run(seed,src,lib,out,cost,resume):
    methods=bank(src)
    fn=library(lib)
    out.mkdir(exist_ok=resume,parents=True)
    if cost:
        cost.mkdir(exist_ok=resume,parents=True)
    save(out/"inputs.json",manifest(seed,src,methods))
    for key,p,perm in cases(seed):
        file=key+".json"
        if resume and (out/file).exists() and (not cost or (cost/file).exists()):
            old=read(out/file)
            check(old["key"]==key and set(old["methods"])==set(methods),"incomplete case")
            continue
        cpu,wall=process_time(),perf_counter()
        problem=build(p,perm)
        pool=engine(fn,problem)
        stem=f"{seed}/{key}"
        start,ties=work_inputs(problem,stem+"/work",STARTS,MULTIPLE*p)
        draws=random(stem+"/draws").integers(Q,size=(STARTS,MULTIPLE*p),dtype=I)
        records={}
        clocks={}
        prepared=process_time()-cpu
        for name in sorted(methods,key=lambda v:sha256((stem+"/"+v).encode()).digest()):
            t=perf_counter()
            result,timing=rollout(pool,methods[name],start,ties,draws)
            records[name]=result
            clocks[name]=dict(**timing,elapsed=perf_counter()-t)
        winners=example(problem,records)
        save(out/file,dict(key=key,p=p,permutation=perm.tolist(),start=start.tolist(),
                           methods=records,winners=winners))
        if cost:
            save(cost/file,dict(setup=prepared,cpu=process_time()-cpu,elapsed=perf_counter()-wall,
                                prices=clocks))
        print(key,*(f"{m}="+str(sum(r["success"] for r in records[m]["trials"]))
                    for m in ("exact","adaptive","square:0.75","learn-0-101","learn-384-101")),
              "best",winners["any"]["iterations"] if winners else None,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",required=True)
    parser.add_argument("--src",type=Path,default=Path("results/period-fit"))
    parser.add_argument("--lib",type=Path,default=Path("build/period.so"))
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cost",type=Path)
    parser.add_argument("--resume",action="store_true")
    run(**vars(parser.parse_args()))
