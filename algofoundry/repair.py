"""Secondary, bounded counterexample-guided experiment per docs/forest-plan.md."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import time
import numpy as np
from .bridge import pullback
from .evaluation import PRIMARY, WEIGHTS, SEEDS, ACTORS
from .experiment import write, digest
from .forest import certify,layout,forced_values,pushforward
from .graph import load,save,train
from .matrix import synthesize,validate
from .specialize import verified_table,save_table,load_table,signatures
from verification.forest import check


def challenge(table,weights=None):
    record=certify(table)
    check(table,record)
    if record["safe"]:
        return record,None
    parents=record["parents"]
    values=forced_values(parents)
    problem,groups=layout(parents)
    record.update(forced=values,optimal_size=max(values))
    check(table,record)
    if weights is not None:
        p,=synthesize([problem],"graph",weights=weights,width=4096,audit=True)
        if p["trace"][0][:3]!=[0,0,1] or len(p["ops"])<problem.direct-values[0]:
            raise ValueError("native policy did not realize the failure")
        target,scalar=pushforward(problem,p)
        returned=pullback(problem,scalar)
        validate(problem,returned)
        if len(returned["ops"])!=len(p["ops"]):
            raise ValueError("loss on round trip")
        rec={k:p[k] for k in ("task","inputs","ops","out","trace")}
        record.update(matrix=problem.edges,program=rec,scalar_taps=[e[2] for e in target.edges],
                      scalar=scalar)
    return record,dict(g=groups,ids=list(range(len(groups))),costs=[problem.direct-x for x in values])


def save_result(name,weights,path):
    scores=verified_table(weights)
    save_table(scores,path/(name+".table.json"))
    result,row=challenge(scores,weights)
    result["weight_hash"]=digest(weights)
    write(path/(name+".proof.json"),result)
    return result,row


def intervene(seed,variant,root):
    folder=root/str(seed)/variant
    end=folder/"run.json"
    if end.exists():
        data=json.loads(end.read_text())
        for event in data:
            tag=event["name"]
            proof=json.loads((folder/(tag+".proof.json")).read_text())
            if digest(folder/(tag+".af"))!=proof["weight_hash"]:
                raise ValueError("changed weights")
            tab=load_table(folder/(tag+".table.json"))
            if verified_table(folder/(tag+".af"))!=tab:
                raise ValueError("stored table differs from its weights")
            check(tab,proof)
        return data
    folder.mkdir(exist_ok=True,parents=True)
    if any(folder.iterdir()):
        raise ValueError("inspect incomplete branch before retrying "+str(folder))
    prior=WEIGHTS/str(seed)/"echo.af"
    archive=[]
    episodes=[]
    for step in range(25):
        label=f"r{step:02d}"
        path=folder/(label+".af")
        w=load(prior)
        log={"name":label}
        if step:
            t=time.process_time()
            log["update"]=train(w,episodes,seed+54000+step,epochs=8,
                batch_size=len(episodes),lr=.004,beta=3.,control=variant)
            log["update"]["cpu_s"]=round(time.process_time()-t,6)
        save(w,path)
        proof,row=save_result(label,path,folder)
        log.update(safe=proof["safe"],order=len(proof["parents"] or []),sha256=digest(path))
        if row:
            log["episode"]=row
        archive.append(log)
        if not row:
            break
        episodes.append(row)
        prior=path
    write(end,archive)
    return archive


def run(root):
    root.mkdir(parents=True,exist_ok=True)
    totals={}
    base=root/"baseline"
    base.mkdir(exist_ok=True)
    for label,fn in [("constant",lambda s:0),("degree",lambda s:-len(s)),
                     ("neighbor",lambda s:sum(s)-100*len(s))]:
        scores={sig:fn(sig) for sig in signatures()}
        proof,_=challenge(scores)
        write(base/(label+".proof.json"),proof)
        save_table(scores,base/(label+".table.json"))
        totals[label]=proof["safe"]
    for seed in SEEDS:
        record={}
        dst=root/str(seed)
        dst.mkdir(exist_ok=True)
        for tag in ACTORS:
            weights=WEIGHTS/str(seed)/(tag+".af")
            proof,row=save_result(tag,weights,dst)
            record[tag]=dict(safe=proof["safe"],order=len(proof["parents"] or []))
        print("checked",seed,[int(record[n]["safe"]) for n in ACTORS],flush=True)
        for name in ["feedback","shuffled"]:
            timeline=intervene(seed,name,root)
            record["repair_"+name]=dict(rounds=len(timeline)-1,safe=timeline[-1]["safe"],
                                        orders=[v["order"] for v in timeline])
            print("repair",seed,name,record["repair_"+name],flush=True)
        totals[str(seed)]=record
    write(root/"summary.json",totals)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("build/forest"))
    run(parser.parse_args().out)
