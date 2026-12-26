"""Plan the additional trials needed to audit a trained filter generator.

Only the starting log and prefix features enter prediction and planning.
Before asking the physical oracle for an answer the proposed batch is
written down. Every branch of the study starts with empty terminal caches.
"""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

import numpy as np

from .anticipate import design,PrefixModel
from .deletions import refits
from .influence import fresh
from .scan_search import read, save
from .trace_fit import encode
from .train_correction import clock,duration,prepare
from .two_attempts import START,EXPLORE,Segment,require

MODES=("lex","next","fitted","reversed")
UNIT=10**6


def features(task,path):
    """The eighteen existing preterminal forecasts for this last branch."""
    u=task.split(path[:-1]).costs[path[-1]]
    return (UNIT,*np.rint(UNIT*np.log1p(np.maximum(u,0))).astype(np.int64).tolist())


def fit(tasks,books):
    """Predict failure on logged paths by penalized logistic regression."""
    data=[(features(t,p),int(not v.success)) for t,b in zip(tasks,books,strict=True)
          for p,v in sorted(b.items())]
    inputs,targets=zip(*data)
    a=np.asarray(inputs,dtype=float)/UNIT
    b=np.asarray(targets,dtype=float)
    w=np.zeros(a.shape[1])
    for _ in range(15):
        p=1/(1+np.exp(-np.clip(a@w,-50,50)))
        gradient=a.T@(p-b)+w
        hessian=a.T@((p*(1-p))[:,None]*a)+np.eye(len(w))
        w-=np.linalg.solve(hessian,gradient)
    require(np.isfinite(w).all(),"invalid failure predictor")
    return np.rint(w*UNIT).astype(np.int64).tolist()


def run_arm(tasks,source,mode,write,weights=None):
    seg=Segment(START,EXPLORE)
    estimators=[PrefixModel(t.h,t.split,seg) for t in tasks]
    books=[{tuple(map(int,p)):m.predict(tuple(map(int,p)),v) for p,v in row["observed"]}
           for m,row in zip(estimators,source,strict=True)]
    size=sum(map(len,books))
    require(mode in MODES,"unknown design strategy")
    if mode in ("fitted","reversed") and weights is None:
        weights=fit(tasks,books)

    @lru_cache(maxsize=None)
    def order(label):
        i,p=label
        t=tasks[i]
        if mode=="next":
            return -features(t,p)[10]
        if mode=="lex":
            return 0
        score=sum(a*b for a,b in zip(features(t,p),weights,strict=True))
        return score if mode=="reversed" else -score

    def projected(i,x,y):
        return estimators[i].run(x,y,lambda p:p in books[i] and books[i][p].success)

    history=[]
    while True:
        proposals,steps,predicted=design(books,projected,order=order)
        asked=sum(t.submissions for t in tasks)
        require(asked==sum(map(len,books))-size,"a trial leaked into planning")
        if not proposals:
            break
        selected=[(source[i]["task"],"".join(map(str,p))) for i,p in sorted(proposals)]
        event=dict(plan=selected,steps=steps,previous=asked,prefixes=sum(len(t.nodes) for t in tasks))
        write(len(history),event)
        found=[]
        for i,p in sorted(proposals):
            require(p not in books[i],"repeated test")
            v=tasks[i].submit(p)
            books[i][p]=estimators[i].predict(p,v.success)
            found.append(dict(success=v.success,cost=v.cost,coords=v.coords))
        history.append(dict(**event,observed=found))
    result=refits([encode(b.values()) for b in books])
    require(predicted==result and all(t.unresolved is None for t in result),"unfinished refit")
    return dict(start=size,extra=asked,arms=len(result),history=history,weights=weights,
                prefixes=sum(len(t.nodes) for t in tasks),mode=mode,
                fits=[(v.loss,v.chosen,v.counts,v.omitted_loss) for v in result])


def weights(values):
    require(len(values)==19 and all(type(v) is int for v in values),"coefficient count")
    return dict(intercept=values[0],coefficients=values[1:],scale=UNIT)


def load_weights(path):
    data=read(path)
    values=[data["intercept"],*data["coefficients"]]
    require(data==weights(values),"invalid failure model")
    return values


def study(data,out,timing,export=None):
    before=clock()
    rows=read(data)
    tasks=[prepare(t["geometry"]) for t in rows]
    out.mkdir(parents=True,exist_ok=False)
    times={"setup":duration(before)}
    for mode in MODES:
        start=clock()
        def record(k,v):
            save(out/f"{mode}-plan-{k}.json",v)
        result=run_arm(fresh(tasks),rows,mode,record)
        times[mode]=duration(start)
        save(out/f"{mode}.json",result)
        if mode=="fitted" and export:
            save(export,weights(result["weights"]))
        print(mode,result["extra"],result["prefixes"],times[mode],flush=True)
    save(timing,times)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path("results/influence/starting.json"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--export",type=Path)
    study(**vars(p.parse_args()))
