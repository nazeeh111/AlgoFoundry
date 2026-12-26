"""Fit conditional read schedules on five frozen stages, with no terminal oracle."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from algofoundry.dispatch import (COUNT,ANALYTIC,ERROR,Program,catalog,fit,labels,
                                  lookup,thresholds)
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require
from bench.unpriced import balanced,inputs


def observe(t):
    anchor=t.gain*t.opt.real
    return thresholds(anchor,t.gain*t.opt.limit-anchor)


def sample(tasks,schedules):
    cuts={}
    for k,paths in schedules.items():
        task=tasks[k]
        cuts[k]=observe(task)
        for p in paths:
            read_one=lookup(task,tuple(map(int,p)))
            x=tuple(read_one(i) for i in range(COUNT))
            yield (k,p),x,labels(x,cuts[k])
        require(not (task.submissions or task.log or task.feedback),"unexpected use of terminal feedback")


def evaluate(models,contexts):
    result={}
    for name,policy in models.items():
        count=Counter(policy.cost(x,y) for x,y in contexts)
        result[name]=[count[2],count[3],count[COUNT],sum(k*v for k,v in count.items())]
    result["resolved_by_any_pair"]=sum(bool(y[1]) for x,y in contexts)
    result["resolved_by_any_triple"]=sum(bool(y[1] or y[2]) for x,y in contexts)
    result["direct"]=sum(y[0] is None for x,y in contexts)
    return result


def run(out,timing):
    out.mkdir(parents=True,exist_ok=False)
    tick=clock()
    tasks=inputs()
    stages=read("results/unpriced-sequence.json")
    selections=[(k,p) for group in stages for k,p in group]
    require(len(set(selections))==len(selections)==2160,"incorrect source schedule")
    other=balanced(tasks)
    schedule={k:[] for k in tasks}
    for k,p in selections+other:
        if p not in schedule[k]:
            schedule[k].append(p)
    work=dict(geometry=duration(tick))
    tick=clock()
    save(out/"inequalities.json",dict(scale=10**7,error=ERROR,coefficients=catalog()))
    work["compilation"]=duration(tick)
    bank={}
    tick=clock()
    for j,(key,x,y) in enumerate(sample(tasks,schedule)):
        bank[key]=(x,y)
        if j%1000==0:
            print(j,"contexts collected",flush=True)
    work["observations"]=duration(tick)
    save(out/"observations.json",[[*key,x] for key,(x,_) in bank.items()])
    history=[]
    models=dict(fixed=ANALYTIC)
    costs={}
    for i,step in enumerate([*stages,other],1):
        if i==6:
            original=history
            history=[]
        tag=f"stage-{i}" if i<=5 else "balanced"
        history.extend(bank[k,p] for k,p in step)
        tick=clock()
        report=fit(history)
        costs[tag]=duration(tick)
        save(out/(tag+".json"),report)
        models[tag]=Program.load(report["adaptive"])
        models[tag+"-static"]=Program.load(report["static"])
        print(tag,report["read_counts"],report["adaptive"],flush=True)
    work["fits"]=costs
    save(timing,work)
    scores={"original":evaluate(models,original),"balanced":evaluate(models,history)}
    save(out/"scores.json",scores)
    print("Original",scores["original"],flush=True)


if __name__=="__main__":
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--timing",type=Path,required=True)
    run(**vars(arg.parse_args()))
