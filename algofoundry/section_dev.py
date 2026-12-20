"""Paired source-only comparisons on every eighth generated derivative task."""
from collections import Counter
from pathlib import Path
from time import process_time,perf_counter
import argparse
from .section_trial import solve,RULES
from .section_model import Rule
from .signal import Spec,geometry
from .slice_data import source_tasks
from .scan import check
from .scan_search import save,read
from .train_section import SEEDS


def run(src,out,cost=None):
    start,clock=process_time(),perf_counter()
    actors={name:name for name in RULES+("lookahead",)}
    for seed in SEEDS:
        for label in ("learn","choice","linear"):
            data=read(src/f"{label}-{seed}.json")
            actors[f"{label}-{seed}"]=Rule(data["checkpoints"]["768"])
    table={key:Counter() for key in actors}
    partial={}
    for stage in range(3):
        for j,(key,spec) in enumerate(source_tasks(stage,64)):
            if j%8!=7:
                continue
            g=geometry(spec)
            check(spec.noise and all(16<=w<=24 for w in spec.noise),"unexpected source profile")
            best=read(src.parent/"section-source"/f"{key}.json")["result"]["result"]["bits"]
            current={}
            for name,agent in actors.items():
                row=solve(g,agent)
                if row["result"]:
                    check(row["result"]["bits"]==best,"source mismatch")
                stats=dict(sections=row["work"]["sections"],blends=row["work"]["blends"],
                           pairs=row["work"]["pairs"],expense=row["expense"],
                           complete=int(row["result"] is not None))
                table[name].update(stats)
                current[name]=stats
            partial[key]=current
    oracle=sum(min(item[x]["expense"] for x in RULES if item[x]["complete"])
               for item in partial.values())
    # The regret of committing to one action given a fixed continuation.
    opportunities=Counter()
    for stage in range(3):
        for j in range(7,64,8):
            row=read(src.parent/"section-source"/f"{stage}-{j:03}.json")
            for d in row["examples"]:
                scores=[r[0]+r[2] for r in d["work"]]
                chosen=scores[d["free"].index(d["axis"])]
                opportunities.update(total=chosen,possible=min(scores),choices=1)
    print("tasks",len(partial),"best fixed per task",oracle,"decisions",opportunities)
    for label,v in table.items():
        print(label,*(v[z] for z in ("complete","sections","blends","expense","pairs")),flush=True)
    save(out,dict(costs=table,tasks=partial,per_task=oracle,local=opportunities))
    if cost:
        save(cost,dict(cpu=process_time()-start,elapsed=perf_counter()-clock))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results/section-fit"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    run(**vars(p.parse_args()))
