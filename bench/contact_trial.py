"""Prospective, matched interventions in perturbed training cohorts.

The test command requires every cohort to have finished training. Each
cohort starts from the initial rule, with no archive of prior outcomes.
"""
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256,shake_256
from pathlib import Path
import json

from algofoundry.intervention import Private,contacts,bridge,best,rank
from algofoundry.correction_proofs import polynomial
from algofoundry.prediction import Prediction
from algofoundry.response_solver import real,threshold
from algofoundry.round_space import Request
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration,fit,propose,stage,digest_model
from algofoundry.two_attempts import Policy,Task,START,EXPLORE,require
from verification.correction import task_proof

COUNT=18
SLOTS=3
SOURCES=dict(derivative=(40,12),block=(10,5),forecast=(10,5),change=(25,12),
             missing=(25,12),cycle=(25,12),surface=(25,12))
MODES=("gap","error","random")


def token(value):
    return sha256(value.encode()).digest()


def skeletons(rows):
    bins={k:set() for k in SOURCES}
    for r in rows:
        clean={k:v for k,v in r["spec"].items() if k not in ("noise","tolerance")}
        bins[clean["family"]].add(json.dumps(clean,separators=(",",":"),sort_keys=True))
    return bins


def draw(seed,index,bins,evaluate,fixture=False):
    """Use disjoint measurement geometries within each pair of sets."""
    name=f"{seed}/restore/{index}"
    for family,(first,second) in SOURCES.items():
        if fixture:
            first,second=3,1
        deck=sorted(bins[family],key=lambda s:token(name+"/skeleton/"+s))
        require(len(deck)>=first+second,"insufficient skeletons")
        for j in (range(first,first+second) if evaluate else range(first)):
            args=dict(json.loads(deck[j]),noise=[],tolerance="1/100")
            domain=Prediction if stage(family)>=3 else Request
            length=domain.parse(args).n+1
            key=f"{family}-{j:02}"
            coins=shake_256(f"{name}/{key}/uncertainty".encode()).digest(length+1)
            args["noise"]=[9+v%23 for v in coins[:-1]]
            args["tolerance"]=str(Fraction(1,40+coins[-1]%161))
            yield key,args


def generate(seed,index,bins,evaluate,fixture=False):
    rows=[]
    tasks=[]
    for key,spec in draw(seed,index,bins,evaluate,fixture):
        opt,root=(polynomial(Request.parse(spec)) if stage(spec["family"])<3 else
                  real(Prediction.parse(spec)))
        result=threshold(opt,root,max_subproblems=50000)
        require(result["status"]=="success",(index,key,result["status"]))
        nodes,_=task_proof(json.loads(json.dumps(result["proof"])))
        rows.append(dict(key=key,reference=result,proof_nodes=nodes))
        tasks.append(Task(opt,result["proof"]["bits"]))
    return tasks,rows


def train(tasks,rows,skip=None):
    """Cold start. Charge distinct outcomes each time they enter a learner's log."""
    group=[]
    w=START
    events=[]
    for j in range(5):
        for i,(t,r) in enumerate(zip(tasks,rows,strict=True)):
            if i!=skip and stage(r["reference"]["proof"]["spec"]["family"])==j:
                group.append(Private(t))
        for k in range(3):
            before=w
            endpoint=EXPLORE if not k else propose(group,"continuous")[0]
            w,stats=fit(group,w,endpoint)
            cert=stats["certificate"]
            events.append(dict(stage=j+1,x=cert["x"],y=cert["y"],loss=cert["loss"],
                               count=cert["count"],measured=sum(len(t.log) for t in group),
                               model=digest_model(w)))
    return w,group,events,(before,endpoint,cert)


def candidate(original,incumbent,tasks,rows,index):
    alternative,history,events,_=train(tasks,rows,index)
    omitted=Private(tasks[index])
    missed=sum(not v.success for v in Task.propose(omitted,alternative))
    endpoint=events[-1]["loss"]+missed
    applied=bridge(original,incumbent,alternative)
    if applied["same"]:
        w=incumbent
        value=endpoint
    else:
        w=Policy.load(applied["chosen"])
        value=applied["certificate"]["loss"]
    require(value<=endpoint,"lost omitted endpoint")
    fresh=sum(map(len,applied["new"].values()))
    return dict(key=rows[index]["key"],stages=events,direct=endpoint,
                omission=missed,loss=value,alternative=alternative.export(),trained=w.export(),
                restored_trials=len(omitted.log),fresh=fresh,fit=applied,
                trials=sum(len(v.log) for v in history)+len(omitted.log)+fresh)


def learn(seed,index,tasks,rows):
    mark=clock()
    w,log,events,section=train(tasks,rows)
    cost={"base":duration(mark)}
    baseline=events[-1]["loss"]
    start=clock()
    scores,extras=contacts(log,*section)
    cost["diagnostic"]=duration(start)
    charged=sum(map(len,extras["new"].values()))
    order=sorted(range(len(rows)),key=lambda j:token(f"{seed}/restore/{index}/pick/{rows[j]['key']}"))
    choices={k:rank(scores,k,order)[:SLOTS] for k in MODES}
    raw={}
    for j in sorted({v for selected in choices.values() for v in selected}):
        start=clock()
        raw[j]=candidate(log,w,tasks,rows,j)
        cost[str(j)]=duration(start)
    arms={}
    for name,selection in choices.items():
        r=best(baseline,[raw[i]["loss"] for i in selection])
        model=w.export() if r<0 else raw[selection[r]]["trained"]
        arms[name]=dict(indices=selection,chosen=None if r<0 else selection[r],
                        source_loss=baseline if r<0 else raw[selection[r]]["loss"],model=model,
                        trials=sum(raw[j]["trials"] for j in selection)+(charged if name=="gap" else 0))
    return dict(stages=events,baseline=w.export(),scores=scores,extra=extras,
                choices=arms,variants=raw,union=sum(len(t.log) for t in tasks)),cost


def score(info,tasks,rows):
    models={"initial":START,"baseline":Policy.load(info["baseline"]),
            **{k:Policy.load(v["model"]) for k,v in info["choices"].items()}}
    result={}
    for label,w in models.items():
        trials=[]
        for t,r in zip(tasks,rows,strict=True):
            private=Private(t)
            attempt=[dict(path="".join(map(str,v.path)),price=v.cost,success=v.success)
                     for v in Task.propose(private,w)]
            trials.append(dict(key=r["key"],paths=attempt))
        result[label]=dict(trials=trials,loss=sum(not v["success"] for t in trials for v in t["paths"]))
    return result


def run(seed,out,timing,mode,fixture=False,indices=None):
    require((fixture and seed=="fixtures") or
            (not fixture and len(seed)==40 and set(seed)<=set("0123456789abcdef")),"seed")
    train_mode=mode=="train"
    base=out/("source" if train_mode else "test")
    for root in (out,timing,base):
        root.mkdir(parents=True,exist_ok=True)
    bins=skeletons(read("results/correction-inputs.json"))
    size=1 if fixture else COUNT
    settings=dict(seed=seed,fixture=fixture,cohorts=size,slots=SLOTS)
    save(out/"settings.json",settings)
    if not train_mode:
        require(all((out/"source"/f"{i:02}.json").is_file() for i in range(size)),"source phase incomplete")
    for i in range(size) if indices is None else indices:
        require(0<=i<size,"cohort")
        dest=base/f"{i:02}.json"
        timefile=timing/f"{mode}-{i:02}.json"
        if dest.exists() and timefile.exists():
            stored=read(dest)
            require(stored["cohort"]==i and len(stored["references"])==
                ((21 if train_mode else 7) if fixture else (160 if train_mode else 70)),"incomplete output")
            continue
        mark=clock()
        tasks,rows=generate(seed,i,bins,not train_mode,fixture)
        elapsed=dict(prepare=duration(mark))
        start=clock()
        if train_mode:
            result,elapsed["calls"]=learn(seed,i,tasks,rows)
            print(i,"base",result["stages"][-1]["loss"],"strict",sum(s["gap"]>0 for s in result["scores"]),
                  "candidates",[(k,v["source_loss"]) for k,v in result["choices"].items()],flush=True)
        else:
            result=score(read(out/"source"/f"{i:02}.json")["result"],tasks,rows)
            print(i,{k:v["loss"] for k,v in result.items()},flush=True)
        elapsed["overall"]=duration(start)
        save(dest,dict(cohort=i,references=rows,result=result))
        if not timefile.exists():
            save(timefile,elapsed)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("train","test"))
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--indices",type=int,nargs="+")
    run(**vars(p.parse_args()))
