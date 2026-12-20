"""Frozen panel. No weight updates, retries inside a search or target feedback."""
import argparse
from math import comb,isfinite
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
from .scan import check
from .scan_search import read,save
from .guard_cases import panel,chart
from .guard import decode
from .guard_source import histories
from .guard_runtime import runtime
from .guard_controls import Memory
from .guard_solver import solve,replay
from .train_guard import SEEDS,KINDS,STEPS

FROZEN=("radial","orthogonal","gram","lobatto","smooth","fw1","fw4","fw16","fw64")
STAGES=(0,16,64,512,1024,1536)
TIMED=("plain","learn-0-101","learn-1536-101","synthetic-101","radial","gram","smooth",
       "fw4","fw16","fw64","convex","joint")
ROUNDS=3


def actors(src,setup):
    items={name:name for name in FROZEN}
    start,clock=process_time(),perf_counter()
    items["memory"]=Memory(list(histories()))
    setup.update(memory_cpu=process_time()-start,memory_elapsed=perf_counter()-clock)
    for seed in SEEDS:
        for kind in KINDS:
            trial=read(src/f"{kind}-{seed}.json")
            check(trial["seed"]==seed and trial["kind"]==kind and
                  trial["per_stage"]==STEPS and not trial["reflection"],"trial fields")
            checkpoints=trial["checkpoints"]
            if kind=="learn":
                for t in STAGES:
                    items[f"learn-{t}-{seed}"]=decode(checkpoints[str(t)])
            else:
                items[f"{kind}-{seed}"]=decode(checkpoints[str(3*STEPS)])
    released=read("model/guard.json")["weights"]
    check(all(v.tolist()==released[k] for k,v in items["learn-1536-101"].items()),"release identity")
    return items


def score(task,x):
    if not task.graph:
        return sum(map(abs,x))
    a=sum(i*abs(t) for i,t in enumerate(x))
    b=task.r*sum(map(abs,x))-a
    check(a%task.r==0,"divisibility")
    return 2*(task.r+max(a,b)//task.r)


def selected(task):
    return task.r==task.k+6 and (task.graph or task.gain==2)


def metadata(seed,src,items,tasks):
    check(len(seed)==40 and set(seed)<=set("0123456789abcdef"),"full freeze revision required")
    paths=[Path("algofoundry")/(x+".py") for x in
           ("guard","guard_runtime","guard_cases","guard_controls","guard_solver","guard_source","guard_trial",
            "train_guard","scan","scan_bound","scan_search")]
    paths.extend(map(Path,["docs/guard-plan.md","docs/guard-freeze.md","model/guard.json",
                           "model/guard.safetensors","results/scan-bound.json"]))
    return dict(seed=seed,files={str(p):sha256(p.read_bytes()).hexdigest() for p in paths},
                fitted={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(src.glob("*.json"))},
                cases=[t.key for t in tasks],actors=list(items),memory_queries=items["memory"].preparation,
                timed=[t.key for t in tasks if selected(t)],panel=TIMED,rounds=ROUNDS)


def check_stencils(task,accepted):
    check(bool(accepted),"lost baseline stencil")
    for x in accepted:
        moments=[sum(comb(i,j)*a for i,a in enumerate(x)) for j in range(task.k+1)]
        check(moments==[0]*task.k+[(-1)**task.k*task.gain],"incorrect derivative gain")


def evaluate(task,items):
    cpu,clock=process_time(),perf_counter()
    plain,accepted,history=solve(task,history=True)
    measures={"plain":dict(cpu=process_time()-cpu,elapsed=perf_counter()-clock)}
    if not task.graph:
        check_stencils(task,accepted)
    data={"plain":plain}
    for name,actor in items.items():
        cpu,clock=process_time(),perf_counter()
        data[name]=replay(task,actor,history)
        measures[name]=dict(cpu=process_time()-cpu,elapsed=perf_counter()-clock)
    for name,actor in (("convex",None),("joint",items["learn-1536-101"])):
        cpu,clock=process_time(),perf_counter()
        data[name],found,_=solve(task,actor,terminal=True)
        measures[name]=dict(cpu=process_time()-cpu,elapsed=perf_counter()-clock)
        check(found==accepted,"terminal solver disagreement")
    best=min(([score(task,x),x] for x in accepted),default=None)
    return dict(task=asdict(task),chart=chart(task),accepted=accepted,best=best,trials=data),measures


def sequence(task,seed):
    for iteration in range(ROUNDS):
        order=sorted(TIMED,key=lambda label:sha256(
            f"{seed}/{task.key}/{iteration}/{label}".encode()).digest())
        for name in order:
            yield iteration,name


def validate_time(record,task,seed,identity):
    check(record["identity"]==identity,"timing belongs to different data")
    rows=record["rows"]
    check([(x["round"],x["name"]) for x in rows]==list(sequence(task,seed)),
          "different or duplicated timing row")
    check(all(isfinite(x[t]) and x[t]>0 for x in rows for t in ("cpu","elapsed")),
          "timing measurement missing")


def bench(task,items,result,seed):
    for iteration,name in sequence(task,seed):
        actor=items["learn-1536-101"] if name=="joint" else items.get(name)
        start,clock=process_time(),perf_counter()
        row,found,_=solve(task,actor,terminal=name in ("convex","joint"))
        spent,wall=process_time()-start,perf_counter()-clock
        check(row==result["trials"][name] and found==result["accepted"],"fresh search mismatch")
        yield dict(round=iteration,name=name,cpu=spent,elapsed=wall)


def trial(seed,src,out,cost,timing,resume):
    initial,when=process_time(),perf_counter()
    tasks=list(panel())
    setup={}
    environment=runtime() if timing else None
    items=actors(src,setup)
    meta=metadata(seed,src,items,tasks)
    if timing:
        check(cost is not None and out.is_dir(),"timing needs results and a cost directory")
    else:
        out.mkdir(parents=True,exist_ok=resume)
    save(out/"inputs.json",meta)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
        if not (cost/"setup.json").exists():
            save(cost/"setup.json",dict(**setup,cpu=process_time()-initial,elapsed=perf_counter()-when,environment=environment))
    for task in tasks:
        name=task.key+".json"
        if timing:
            if not selected(task):
                continue
            identity=dict(task=task.key,inputs=sha256((out/"inputs.json").read_bytes()).hexdigest(),
                          record=sha256((out/name).read_bytes()).hexdigest(),runtime=environment)
            if resume and (cost/name).exists():
                validate_time(read(cost/name),task,seed,identity)
                continue
            result=read(out/name)
            values=list(bench(task,items,result,seed))
            receipt=dict(rows=values,identity=identity)
            validate_time(receipt,task,seed,identity)
            check(runtime()==environment,"environment changed during timing")
            save(cost/name,receipt)
            print("verified fresh searches",task.key,len(values),flush=True)
            continue
        if resume and (out/name).exists() and (not cost or (cost/name).exists()):
            record=read(out/name)
            check(record["task"]==asdict(task) and len(record["trials"])==len(items)+3,
                  "trial incomplete")
            continue
        record,measures=evaluate(task,items)
        save(out/name,record)
        if cost:
            save(cost/name,measures)
        print(task.key,"best",record["best"][0] if record["best"] else None,
              "accepted",len(record["accepted"]),
              "charged",*(record["trials"][name]["charged"] for name in ("plain","learn-0-101",
                "learn-1536-101","fw64","convex","joint")),
              "convex [survivors,endpoints]",
              [record["trials"]["convex"][key] for key in ("leaves","endpoints")],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",required=True)
    p.add_argument("--src",type=Path,default=Path("results/guard-fit"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--timing",action="store_true")
    p.add_argument("--resume",action="store_true")
    opts=p.parse_args()
    trial(**vars(opts))
