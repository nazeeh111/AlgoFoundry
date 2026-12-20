"""No teacher access. All shifts are evaluated from the exported numeric tensors."""
from pathlib import Path
import argparse
from time import process_time,perf_counter
from .interaction import encode,require
from .interaction_inputs import stress
from .interaction_panel import controls,DEFAULT,pack
from .learn_interactions import TASKS,write


def evaluate(seed,out,root=DEFAULT,costs=None):
    out.mkdir(exist_ok=False,parents=True)
    start,clock=process_time(),perf_counter()
    models={k:controls(root,k) for k in TASKS}
    rows=[]
    answers=0
    for group,rep,p,batches in stress(seed):
        record={}
        for task,arms in models.items():
            scored={}
            for arm,m in arms.items():
                # The repeat has identical weights, but we execute both.
                scored[arm]=encode([m.response(p,marks) for marks in batches])
                answers+=len(batches)
            record[task]=scored
        rows.append(dict(group=group,orientation=rep,parent=p,marks=batches,scores=record))
        if rep==2:
            print(group,"complete",flush=True)
    raw=pack(out/"shift.json.gz",rows)
    write(out/"shift.json",dict(seed=seed,orientations=len(rows),predictions=answers,sha256=raw))
    if costs:
        write(costs,dict(cpu=process_time()-start,elapsed=perf_counter()-clock))


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--models",type=Path,default=DEFAULT)
    a.add_argument("--seed",required=True)
    a.add_argument("--out",type=Path,default=Path("build/interaction-shift"))
    a.add_argument("--costs",type=Path)
    opts=a.parse_args()
    evaluate(opts.seed,opts.out,opts.models,opts.costs)
