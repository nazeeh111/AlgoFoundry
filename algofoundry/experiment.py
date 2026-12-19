"""Locked AF3 curriculum. No target-family generator is imported by this module."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np

from .graph import collect, init, train, load, save
from .sources import source, key
from .specialize import verified_table, save_table

SEEDS = [101, 211, 307, 401, 503]
PHASES = [("dense", 256, 53101), ("sparse", 864, 53102), ("echo", 384, 53103)]
WIDTH = 12
SCHEDULE = dict(epochs=8, batch_size=96, beta=1.9)
TRAIN_NAMES = ["start", "dense", "sparse", "echo"]
CONTROLS = ["shuffled", "repeat", "restart", "last"]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def curriculum():
    phases, used = [], []
    for name, n, seed in PHASES:
        tasks = source(name,n,seed,used)
        phases.append(tasks)
        used.extend(tasks)
    if len({key(t) for t in used}) != len(used) or any(t.n!=1 or t.m!=1 for t in used):
        raise ValueError("training split violation")
    return phases


def checkpoint(root, name, w):
    file = root/(name+".af")
    sha = save(w,file)
    t = verified_table(file)
    file2 = root/(name+".table.json")
    save_table(t,file2)
    return {"sha256":sha, "table_sha256":digest(file2), "ordered_patterns":65536}


def informative(rows):
    return [r for r in rows if len(set(r["costs"]))>1]


def cycle(rows, n):
    return [rows[k % len(rows)] for k in range(n)]


def verify_run(root, seed):
    report = json.loads((root/"run.json").read_text())
    if report["seed"] != seed or report["phases"] != [list(v) for v in PHASES]:
        raise ValueError("unexpected configuration")
    for name,obj in report["checkpoints"].items():
        if digest(root/(name+".af"))!=obj["sha256"] or digest(root/(name+".table.json"))!=obj["table_sha256"]:
            raise ValueError("checkpoint changed")
    for i,obj in enumerate(report["collection"]):
        raw = gzip.decompress((root/f"phase{i}.jsonl.gz").read_bytes())
        if hashlib.sha256(raw).hexdigest()!=obj["sha256"]:
            raise ValueError("experience changed")
    return report


def run(root, seed, controls=True):
    root.mkdir(parents=True, exist_ok=True)
    if (root/"run.json").exists():
        r = verify_run(root,seed)
        if controls and not set(CONTROLS)<=r["checkpoints"].keys():
            raise ValueError("existing run excludes controls, use another destination")
        print("verified existing",root,flush=True)
        return r
    if any(root.iterdir()):
        raise ValueError("incomplete run, inspect artifacts and choose a fresh destination")
    phases=curriculum()
    start, cpu=time.monotonic(),time.process_time()
    report={"seed":seed, "phases":PHASES, "numpy": np.__version__,
            "python":platform.python_version(), "platform":platform.machine(),
            "width":WIDTH, "schedule":SCHEDULE, "collection":[], "fit":{}, "checkpoints":{}}
    c=report["checkpoints"]
    c["start"]=checkpoint(root,"start",init(seed))
    seen, slices=[],[]
    for i,tasks in enumerate(phases):
        before=root/(TRAIN_NAMES[i]+".af")
        new, cost=collect(tasks,seed+4000+i,before,root/f"phase{i}.jsonl.gz",width=WIDTH,teacher="graph")
        report["collection"].append(cost)
        seen.extend(new)
        slices.append(informative(new))
        name=TRAIN_NAMES[i+1]
        w=load(before)
        t=time.process_time()
        fit=train(w, seen, seed+8000+i, lr=.012/(1+.25*i), **SCHEDULE)
        fit["cpu_s"]=round(time.process_time()-t,5)
        c[name]=checkpoint(root,name,w)
        report["fit"][name]=fit
        print(seed,name,cost["decisions"],fit["steps"],fit["loss"][-1],c[name]["sha256"][:16],flush=True)

    if controls:
        # Controls are deliberately paired on the on-policy corpus. They do
        # not collect states from a second agent under a different policy.
        for ctrl in CONTROLS:
            w=load(root/"start.af")
            events=[]
            for i in range(3):
                prefix=sum(slices[:i+1],[])
                if ctrl=="restart" and i<2:
                    continue
                if ctrl=="repeat":
                    data=cycle(slices[0],len(prefix))
                elif ctrl=="last":
                    data=cycle(slices[2],len(prefix))
                else:
                    data=prefix
                t=time.process_time()
                fit=train(w,data,seed+8000+i,lr=.012/(1+.25*i),
                          control="shuffled" if ctrl=="shuffled" else "", **SCHEDULE)
                fit["cpu_s"]=round(time.process_time()-t,5)
                # Serialize at phase boundaries with the same 14-digit rounding.
                for a in w:
                    a.flat[:]=[float(format(x,".14g")) for x in a.flat]
                events.append(fit)
            c[ctrl]=checkpoint(root,ctrl,w)
            report["fit"][ctrl]=events
            print(seed,ctrl,events[-1]["loss"][-1],flush=True)
    report["parent_cpu_s"]=round(time.process_time()-cpu,5)
    report["elapsed_s"]=round(time.monotonic()-start,3)
    write(root/"run.json",report)
    return verify_run(root,seed)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("build/research"))
    parser.add_argument("--seeds",type=int,nargs="+",default=SEEDS)
    parser.add_argument("--main-only",action="store_true")
    args=parser.parse_args()
    for seed in args.seeds:
        run(args.out/str(seed),seed,not args.main_only)


if __name__=="__main__":
    main()
