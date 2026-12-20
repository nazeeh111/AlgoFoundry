"""Fit policies on p <= 31 before the compact synthesis experiment."""
import argparse
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
from safetensors.numpy import save as pack
from safetensors.numpy import load as unpack
from .period_rl import (engine,library,direct_grid,build,learn,decode,encode,ACTIONS,
                        REPEATS,GROUPS,SOURCE)
from .train_period import fit,STAGES
from .scan_search import save,read
from .scan import check

SEEDS=(101,211,307,401,503)
SCHEDULE=((11,13,17),(19,23),(29,31))
MODES=("learn","repeat","last","flat","broken")
STEPS=128


def export(out,destination):
    destination.mkdir(parents=True,exist_ok=True)
    log=read(out/"learn-101.json")
    parameters=log["checkpoints"][str(STEPS*len(SCHEDULE))]
    raw=pack(decode(parameters))
    check(parameters==encode(unpack(raw)),"Safetensors round trip")
    path=destination/"period.safetensors"
    if path.exists():
        check(path.read_bytes()==raw,"different deployed policy")
    else:
        path.write_bytes(raw)
    save(destination/"period.json",dict(seed=101,updates=3*STEPS,weights=parameters,
                                       source=SOURCE,sha256=sha256(raw).hexdigest(),
                                       actions=ACTIONS))


def train(out,cost,model,lib,resume=False):
    cpu,wall=process_time(),perf_counter()
    out.mkdir(exist_ok=resume,parents=True)
    if cost:
        cost.mkdir(exist_ok=resume,parents=True)
    fn=library(lib)
    spaces={p:build(p) for p in sum(STAGES,())}
    pool={p:engine(fn,spaces[p]) for p in sum(SCHEDULE,())}
    grids={p:direct_grid(e.space) for p,e in pool.items()}
    save(out/"training.json",dict(source=SOURCE,seeds=SEEDS,schedule=SCHEDULE,steps=STEPS,
                                  modes=MODES,actions=ACTIONS,starts=GROUPS,paired=REPEATS,
                                  counterfactual=STAGES))
    if cost and not (cost/"setup.json").exists():
        save(cost/"setup.json",dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall))
    for seed in SEEDS:
        for name in MODES+("inverse",):
            path=f"{name}-{seed}.json"
            if resume and (out/path).exists() and (not cost or (cost/path).exists()):
                log=read(out/path)
                check(log["seed"]==seed and len(log["history"])==3*STEPS and
                      log.get("mode",log.get("kind"))==("learn" if name=="inverse" else name),
                      "incomplete log")
                continue
            cpu,wall=process_time(),perf_counter()
            if name=="inverse":
                log=fit(spaces,seed,STEPS)
            else:
                log=learn(pool,seed,SCHEDULE,STEPS,name,grids)
            save(out/path,log)
            timing=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall)
            if cost:
                save(cost/path,timing)
            print(seed,name,round(timing["cpu"],4),"" if name=="inverse" else
                  [sum(item["work"] for item in log["history"][i:i+STEPS])
                   for i in range(0,3*STEPS,STEPS)],flush=True)
    if model:
        export(out,model)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cost",type=Path)
    parser.add_argument("--model",type=Path)
    parser.add_argument("--lib",type=Path,default=Path("build/period.so"))
    parser.add_argument("--resume",action="store_true")
    train(**vars(parser.parse_args()))
