"""Independently reconstruct the last-section fits and replay all deleted models."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
import runpy

audit=runpy.run_path(str(Path(__file__).with_name("influence.py")))
helper=audit["helper"]
check,read,Replay=(helper[x] for x in ("check","read","Replay"))
BASE=Path("results/omissions")
CHECKS=(0,189,249,459,549)
STOPS=(189,249,459,549,639)


def digest(file):
    return sha256(Path(file).read_bytes()).hexdigest()


def identity(model):
    check(len(model["branch"])==19 and len(model["priority"])==27 and
          model["scale"]>0 and gcd(model["scale"],*model["branch"],*model["priority"])==1,
          "expected reduced weights")
    return sha256(json.dumps(model,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def models(src):
    d=read(src/"all.json")
    signature=d["signature"]
    check(not signature["cold"] and d["indices"]==list(CHECKS),"incorrect manifest")
    check(signature["inputs"]==digest("results/correction-inputs.json"),"input digest")
    check(signature["baseline"]==[digest(f"results/correction/fits/continuous/stage-{j}.json")
                                  for j in range(1,6)],"baseline histories")
    for file,value in signature["files"].items():
        check(file in {"bench/correction_delete.py",*("algofoundry/"+x+".py" for x in (
            "two_attempts","train_correction","trace_fit","adjacent_signals","adjacent","rounding",
            "round_space","response_solver","prediction"))},"unexpected file")
        check(digest(file)==value,"source hash")
    check(len(signature["files"])==10,"incomplete sources")
    rows=d["rows"]
    check(len(rows)==639,"case count")
    for j,row in enumerate(rows):
        at=next(k for k,n in enumerate(STOPS,1) if j<n)
        check(at==row["deleted_at"] and len(row["history"])==6-at,"omission stage")
        for k,step in enumerate(row["history"],at):
            check(step["stage"]==k and step["cases"]==STOPS[k-1]-1
                  and len(step["turns"])==3,"incorrect history")
            for x,y,z,n in step["turns"]:
                check(0<=min(x,y)<=max(x,y)<65536 and 0<=z<=step["cases"]*2 and
                      1<=n<=1<<32,"invalid fit parameters")
        check(step["model"]==identity(row["model"]),"weight digest")
    return rows


def trial(case,w):
    result=[]
    for path in case.run(w):
        v=case.trial(path)
        result.append(dict(path="".join(map(str,path)),cost=v["cost"],success=v["rank"] is None))
    return result


def outcome(rows):
    return int(rows[0]["success"]),int(rows[-1]["success"])


def compare(a,b):
    x,y=outcome(a)
    i,j=outcome(b)
    return dict(first_better=int(i>x),first_worse=int(i<x),final_better=int(j>y),
                final_worse=int(j<y),first_move=int(a[0]["path"]!=b[0]["path"]),
                different=int(a!=b),loss_before=2-x-y,loss_after=2-i-j,
                gain=int(i+j>x+y),regression=int(i+j<x+y))


def across(cases,baseline,records,weights):
    """Retain the outcome and trajectory differences for every omitted model."""
    lines=[]
    patterns=set()
    memo={}
    for w in weights:
        tag=identity(w)
        if tag not in memo:
            variants=[trial(c,w) for c in cases]
            details=Counter()
            for a,b in zip(records,variants,strict=True):
                details.update(compare(a,b))
            sequence=[[e["path"] for e in r] for r in variants]
            trajectory=sha256(json.dumps(sequence,separators=(",",":")).encode()).hexdigest()
            patterns.add(trajectory)
            memo[tag]=dict(trajectory=trajectory,**details)
        lines.append(memo[tag])
    counts=Counter()
    for r in lines:
        counts.update({"any_"+k:int(r[k]>0) for k in ("first_move","different","gain","regression")})
        counts["equal_total"]+=int(r["loss_after"]==r["loss_before"])
        counts["improved_total"]+=int(r["loss_after"]<r["loss_before"])
        counts["worse_total"]+=int(r["loss_after"]>r["loss_before"])
    return dict(unique_models=len(memo),unique_trajectories=len(patterns),**counts,
                loss_range=[min(r["loss_after"] for r in lines),max(r["loss_after"] for r in lines)],
                results=lines)


def run(src):
    rows=models(src)
    section=read(src/"section.json")
    refs=read("results/correction/references.json")
    baseline=read("model/correction.json")
    check(section["chosen"]==section["start"]==baseline,"wrong section")
    check(section["source"]==[r["key"] for r in rows]==[r["key"] for r in refs],"order")
    print("Recomputing task geometry and frozen deletion optima",flush=True)
    cases=[Replay(u["proof"]) for u in refs]
    groups=[]
    for c,entries in zip(cases,section["traces"],strict=True):
        paths=[audit["trace"](c,e) for e in entries]
        groups.append(list(helper["boxes"](c,paths,section["start"],section["end"])))
    summary,shape=audit["correct"](groups,section["records"])
    check(summary==section["summary"],"section mismatch")
    initial=[trial(c,baseline) for c in cases]
    panels={}
    print("All fixed-direction fits verified",shape,flush=True)
    for method in ("frozen","adaptive"):
        total=Counter()
        stages=defaultdict(Counter)
        tests=[]
        weights=[]
        for i,(c,row,a) in enumerate(zip(cases,rows,initial,strict=True)):
            if method=="frozen":
                z=section["records"][i+1]
                w=helper["weight_step"](section["start"],section["end"],*z["chosen"])
            else:
                w=row["model"]
            b=trial(c,w)
            delta=compare(a,b)
            delta.update(weight_change=int(w!=baseline),cases=1)
            if method=="adaptive":
                check(b==row["prediction"],"omitted trajectory mismatch "+row["key"])
                delta.update(queries=row["history"][-1]["evaluations"])
            else:
                check(z["omitted_loss"]==delta["loss_after"],"incorrect frozen prediction")
            weights.append(w)
            tests.append(dict(key=row["key"],initial=a,removed=b,weights=identity(w)))
            stages[row["deleted_at"]].update(delta)
            total.update(delta)
        check(total["loss_before"]==summary["loss"],"baseline loss")
        print(method,dict(total),flush=True)
        cross=across(cases,baseline,initial,weights)
        if method=="adaptive":
            for row,changes,v in zip(rows,cross["results"],tests,strict=True):
                check(changes["loss_after"]-2+sum(outcome(v["removed"]))==
                      row["history"][-1]["turns"][-1][2],"last training loss mismatch")
        print("across all inputs",{k:v for k,v in cross.items() if k!="results"},flush=True)
        panels[method]=dict(total=total,stages=stages,omitted=tests,external=cross)
    return panels


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=BASE)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    result=run(args.source)
    if args.out:
        with args.out.open("x") as file:
            json.dump(result,file,sort_keys=True,separators=(",",":"))
            file.write("\n")
