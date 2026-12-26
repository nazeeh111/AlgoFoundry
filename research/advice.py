"""Reconstruct the exploratory trial-acquisition comparison at fixed directions.

The predictor and every geometry are exposed. The fixed start uses a
known optimizer. No result here is part of the prospective field study.
"""
from argparse import ArgumentParser
from copy import copy
from pathlib import Path

from algofoundry.advice import World,proposal,learn
from algofoundry.experiment_design import load_weights
from algofoundry.train_correction import prepare,clock,duration,read,save
from algofoundry.two_attempts import Segment,START,EXPLORE,require


def fresh(worlds):
    """Share pretrial geometry only, with fresh oracles and empty logs."""
    for original in worlds:
        item=copy(original)
        task=item.original=copy(original.original)
        task.log={}
        task.feedback={}
        task.nodes=dict(original.original.nodes)
        task.lookups=task.submissions=0
        yield item


def run(out,timing):
    out.mkdir(parents=True,exist_ok=False)
    mark=clock()
    worlds=[World(prepare(r),Segment(START,EXPLORE)) for r in read("results/correction-inputs.json")]
    w=load_weights("model/acquisition.json")
    meta=dict(cases=len(worlds),candidate_paths=sum(len(v.catalog) for v in worlds),
              prefixes=sum(len(v.original.nodes) for v in worlds))
    require(meta==dict(cases=639,candidate_paths=5172,prefixes=10517),"prior geometry")
    print(meta,flush=True)
    times={"prepare":duration(mark)}
    meta["arms"]={}
    for method in ("learned","next","extrapolate","residual","constant"):
        stamp=clock()
        scores=[t.scores(method,w) for t in worlds]
        warm=proposal(worlds,scores)
        times["prior-"+method]=duration(stamp)
        for kind,seed in (("warm",None),("zero",(0,0)),("fixed",(702,11542))):
            name=method+"-"+kind
            dest=out/(name+".json")
            stamp=clock()
            replicas=list(fresh(worlds))
            result=learn(replicas,scores,seed)
            times[name]=duration(stamp)
            require(result["optimum"]["loss"]==215 and result["optimum"]["count"]==23439,
                    "reference section mismatch")
            require(not any(t.original.submissions or t.original.log for t in worlds),"reused outcomes")
            asked=sum(t.original.submissions for t in replicas)
            joined=sum(len(t.original.log) for t in replicas)
            require(joined==result["closed"] and all(set("".join(map(str,p)) for p in t.original.log)==
                    set(paths) for t,paths in zip(replicas,result["labels"],strict=True)),
                    "more price accesses than accounted for")
            meta["arms"][name]=dict(seed=warm if seed is None else seed,first=result["initial"],
                                    final=joined,requests=asked,rounds=len(result["history"]))
            print(name,meta["arms"][name],flush=True)
            save(dest,result)
    save(out/"summary.json",meta)
    save(timing,times)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
