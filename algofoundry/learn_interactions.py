"""Regenerate the gluing weights. Keep scalar teachers outside the learner."""
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json
from .edits import count,load
from .interaction import Algebra,encode,require
from .realize import fit,fit_mark,path_control

PLAN="583c347df69560fc726d109aaef52628873cce04"
PRIOR=Path("model/second-edits.json")
TASKS=("matching","reliability","pairs","mixture","distance")


def coefficients():
    # The oracle makes the numerical values. The learner accepts only a
    # callable and never receives these fields or a task identifier.
    stream=sha256((PLAN+"/rational-mixture").encode()).digest()
    return tuple(Q((1 if stream[2*i]%2 else -1)*(1+stream[2*i+1]%7),i+2) for i in range(5))


def distances(parent,disabled):
    depths=[{} for _ in parent]
    for v,p in enumerate(parent):
        depths[v][v]=0
        if p>=0 and v not in disabled:
            depths[v].update({a:d+1 for a,d in depths[p].items()})
    for u in range(len(parent)):
        for v in range(u):
            c=depths[u].keys() & depths[v].keys()
            if c:
                yield min(depths[u][x]+depths[v][x] for x in c)


def teacher(key):
    require(key in TASKS,"invalid scalar teacher")
    weights=load(PRIOR) if key in ("matching","reliability") else None
    coeff=coefficients() if key=="mixture" else None
    def get(p,disabled=()):
        if key=="matching":
            return count(p,weights,disabled)
        if key=="pairs":
            return sum(Q(3,4)**d for d in distances(p,disabled))
        if key=="distance":
            return sum(distances(p,disabled))
        edges=[i for i,u in enumerate(p) if u>=0 and i not in disabled]
        m=len(edges)
        if key=="reliability":
            ans=0
            for mask in range(1<<m):
                cuts=tuple(disabled)+tuple(e for i,e in enumerate(edges) if mask>>i&1)
                ans+=2**(m-mask.bit_count())*count(p,weights,cuts)
            return Q(ans,3**m)
        a,b,d,r,s=coeff
        ans=a*len(p)+b*m
        for mask in range(1,1<<m):
            k=mask.bit_count()
            if k<2:
                continue
            degree={}
            for i,e in enumerate(edges):
                if mask>>i&1:
                    for w in (e,p[e]):
                        degree[w]=degree.get(w,0)+1
            if len(degree)==k+1:
                leaves=sum(v==1 for v in degree.values())
                ans+=d*r**(k-leaves)*s**(leaves-2)
        return ans
    return get


def write(path,data):
    raw=json.dumps(data,sort_keys=True,separators=(",",":"))+"\n"
    with path.open("x") as f:
        f.write(raw)


def learner_run(oracle,repair=False):
    model,log=fit(oracle,repair=repair)
    return dict(model=model.payload(),**log)


def control_run(oracle):
    try:
        base,history=path_control(oracle)
    except ValueError as exc:
        if str(exc)!="singular gluing matrix":
            raise
        return dict(error=str(exc))
    model,samples=fit_mark(base,lambda p,v:oracle(p)-oracle(p,(v,)))
    return dict(model=model.payload(),history=history,marked=samples)


def train(out,costs=None):
    out.mkdir(parents=True,exist_ok=False)
    start,clock=process_time(),perf_counter()
    summary={"plan":PLAN,"teacher_sha256":sha256(PRIOR.read_bytes()).hexdigest(),
             "mixture":encode(coefficients()),"tasks":{}}
    timings={}
    for key in TASKS:
        oracle=teacher(key)
        arms={}
        times={}
        for name,fn in [("fit",learner_run),("restart",learner_run),("classical",control_run)]:
            mark=process_time()
            arms[name]=fn(oracle)
            times[name]=process_time()-mark
        require(arms["restart"]==arms["fit"],"retraining changed a weight")
        fit0=arms["fit"]
        require(len(fit0["history"])==5,"unexpected measurement count")
        path5=[-1,0,1,2,3]
        model=Algebra.from_payload(fit0["model"])
        proposed=model.response(path5)
        # This check is a separate development query. Preserve the uncorrected
        # checkpoint and record the full cost of a refresh if it fails.
        actual=oracle(path5)
        arms["probe"]=dict(parent=path5,predicted=encode(proposed),observed=encode(actual))
        if proposed!=actual:
            mark=process_time()
            arms["repair"]=learner_run(oracle,repair=True)
            times["repair"]=process_time()-mark
        write(out/(key+".json"),arms)
        note=dict(rank=model.width,ordinary=len(fit0["history"]),learned_marked=0,
                  classical_queries=len(arms["classical"].get("history",[])),
                  classical_marked=len(arms["classical"].get("marked",[])),probe=proposed==actual)
        if "repair" in arms:
            note["expanded_rank"]=arms["repair"]["model"]["rank"]
            note["expanded_queries"]=len(arms["repair"]["history"])
        summary["tasks"][key]=note
        timings[key]=times
        print(key,note,flush=True)
        if key=="matching":
            write(out/"selected.json",model.payload())
    write(out/"summary.json",summary)
    if costs:
        write(costs,dict(cpu=process_time()-start,elapsed=perf_counter()-clock,tasks=timings))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("build/interaction-training"))
    parser.add_argument("--costs",type=Path)
    args=parser.parse_args()
    train(args.out,args.costs)
