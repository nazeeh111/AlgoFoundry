"""Refit the complete five-stage learner with each source case absent.

Every learner starts with its own empty experimental log. The benchmark
memoizes immutable physical calculations across reruns. A result enters
a learner's log only on an explicit trial. Count every requested new
path per run independently of whether the benchmark has seen it before.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from algofoundry.scan_search import read,save
from algofoundry.train_correction import split, prepare, fit, propose, clock, duration, digest_model
from algofoundry.two_attempts import Policy, START, EXPLORE, Segment, Task, require
from algofoundry.influence import study


class Repeat:
    """Share evaluations only. The fitter uses the public log, never the memo."""
    walk = Task.walk
    propose = Task.propose

    def __init__(self, task):
        self._base = task
        self.h = task.h
        self.log = {}

    def split(self, prefix):
        return self._base.split(prefix)

    def submit(self, path):
        if path not in self.log:
            self.log[path] = self._base.submit(path)
        return self.log[path]

    def rank_rows(self, path):
        require(path in self.log, "unobserved feedback")
        return self._base.rank_rows(path)


def replay(model, task):
    return [{"path":"".join(map(str,r.path)), "cost":r.cost,"success":r.success}
            for r in task.propose(model)]


def trace_digest(panels):
    return sha256(json.dumps([list(t.log) for t in panels],separators=(",",":")).encode()).hexdigest()


def omit(rows, stages, originals, checkpoints, index, cold=False):
    """Use exactly the unchanged prefix, or start cold as a cross-check."""
    excluded = rows[index]["key"]
    deleted_at = next(j for j,g in enumerate(stages) if excluded in g)
    tasks = []
    model = START
    records = []
    offset = 0
    for j,names in enumerate(stages):
        tasks.extend(Repeat(originals[k]) for k in names if k!=excluded)
        offset += len(names)
        if not cold and j<deleted_at:
            # The held-out example has not yet appeared. Restore the same
            # pre-deletion prefix in chronological per-task order.
            require(len(tasks)==offset,"example already incorporated")
            key_to_task = dict(zip((r["key"] for r in rows[:offset]),tasks,strict=True))
            for u in checkpoints[j]["updates"]:
                for key,items in u["new"].items():
                    for item in items:
                        got = key_to_task[key].submit(tuple(map(int,item["path"])))
                        require(got.cost==item["cost"] and list(got.coords)==item["coords"],
                                "initial log changed")
            model=Policy.load(checkpoints[j]["updates"][-1]["chosen"])
            continue
        turns=[]
        for k in range(3):
            endpoint=EXPLORE if not k else propose(tasks,"continuous")[0]
            model, details=fit(tasks,model,endpoint)
            c=details["certificate"]
            turns.append([c["x"],c["y"],c["loss"],c["count"]])
            if j<deleted_at:
                require(model==Policy.load(checkpoints[j]["updates"][k]["chosen"]),
                        "cold prefix mismatch")
        if j>=deleted_at:
            records.append(dict(stage=j+1,turns=turns,model=digest_model(model),
                                cases=len(tasks),evaluations=sum(len(t.log) for t in tasks)))
    require(len(tasks)==len(rows)-1,"unexpected fit size")
    return dict(key=excluded,deleted_at=deleted_at+1,history=records,model=model.export(),
                trajectory=trace_digest(tasks),prediction=replay(model,Repeat(originals[excluded])))


def frozen(rows, source, checkpoints, out, cost):
    prior,last=checkpoints[-1]["updates"][-2:]
    a = Policy.load(prior["chosen"])
    b = Policy.load(last["proposed"])
    details,elapsed = study(Segment(a,b),list(source.values()))
    require(Policy.load(details["chosen"])==Policy.load(last["chosen"]),"changed last update")
    require(details["summary"]["optima"]==last["certificate"]["count"],"different number of ties")
    save(out,dict(details,source=[r["key"] for r in rows]))
    save(cost,elapsed)


def run(inputs,trained,out,timing,indices=None,cold=False,section=False,resume=False):
    started=clock()
    rows=read(inputs)
    stages=[[r["key"] for r in part] for part in split(rows)]
    require([k for g in stages for k in g]==[r["key"] for r in rows],"source order")
    original={r["key"]:prepare(r) for r in rows}
    checkpoints=[read(trained/f"stage-{j}.json") for j in range(1,6)]
    if section:
        frozen(rows,original,checkpoints,out,timing)
        return
    out.mkdir(exist_ok=resume,parents=True)
    timing.mkdir(exist_ok=resume,parents=True)
    signature=dict(inputs=sha256(inputs.read_bytes()).hexdigest(),cold=cold,
                   baseline=[sha256((trained/f"stage-{j}.json").read_bytes()).hexdigest() for j in range(1,6)],
                   files={s:sha256(Path(s).read_bytes()).hexdigest() for s in
                   ["bench/correction_delete.py",*(f"algofoundry/{k}.py" for k in
                    ("two_attempts","train_correction","trace_fit","adjacent_signals","adjacent",
                     "rounding","round_space","response_solver","prediction"))]})
    save(out/"run.json",signature)
    if not (timing/"initial.json").exists():
        save(timing/"initial.json",duration(started))
    selected=range(len(rows)) if indices is None else indices
    for j in selected:
        require(0<=j<len(rows),"invalid deletion")
        name=f"{j:03}.json"
        if resume and (out/name).exists() and (timing/name).exists():
            record=read(out/name)
            require(record["key"]==rows[j]["key"] and
                    record["history"][-1]["model"]==digest_model(Policy.load(record["model"])),
                    "partial file changed")
            continue
        mark=clock()
        result=omit(rows,stages,original,checkpoints,j,cold)
        save(out/name,result)
        save(timing/name,duration(mark))
        if indices is not None or (j+1)%10==0 or j+1==len(rows):
            print(j+1,result["key"],result["history"][-1]["evaluations"],
                  round(duration(started)["cpu"],2),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--trained",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--indices",type=int,nargs="+")
    p.add_argument("--cold",action="store_true")
    p.add_argument("--section",action="store_true")
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
