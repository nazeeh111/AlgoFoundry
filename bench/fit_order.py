"""Optimize one conditional and both suffix orders from previous forecasts."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from algofoundry.dispatch import Q,thresholds
from algofoundry.query_order import Plan,charge,teach,proofs
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require


def finish(prefix,base):
    return prefix+tuple(x for x in base if x not in prefix)


def models(items):
    result={}
    for name,d in items.items():
        result[name]=Plan.load(d["adaptive"])
        result[name+"-static"]=Plan.load(d["static"])
    base=result["stage-5-static"].prefix
    # Extend the strong hand-derived rule with the fitted unconditional priority.
    def extend(p):
        return finish((2,*p),base)[1:]
    result["analytic"]=Plan((2,),2,Q,extend((11,3)),extend((3,11)))
    final=result["stage-5"]
    if final.test is not None:
        result["reset"]=Plan(final.prefix,final.test,0 if final.test in range(4,10) else Q,
                             final.low,final.high)
        result["reversed"]=Plan(final.prefix,final.test,final.cut,final.high,final.low)
    result["listed"]=Plan(tuple(range(12)),None,None,(),())
    return result


def assess(programs,examples):
    result={}
    for key,v in programs.items():
        hist=Counter(charge(v,x,m) for x,m in examples)
        result[key]=dict(counts=sorted(hist.items()),total=sum(k*n for k,n in hist.items()))
    return result


def example_bank(source):
    costs={}
    for r in read("results/measurement-model/batch.json"):
        g=r["geometry"]
        level=F(g["real"])*(1<<g["bits"])
        costs[r["task"]]=thresholds(level,level*F(g["spec"]["tolerance"]))
    return {(key,p):(x,proofs(x,costs[key])) for key,p,x in read(source/"observations.json")}


def run(source,out,timing):
    out.mkdir(parents=True,exist_ok=False)
    tick=clock()
    bank=example_bank(source)
    schedules=read("results/unpriced-sequence.json")
    other=read("results/unpriced/balanced.json")["inputs"]
    work={"prepare":duration(tick)}
    cases=[]
    reports={}
    for j,stage in enumerate([*schedules,other],1):
        key="balanced" if j==6 else f"stage-{j}"
        if j==6:
            history=cases
            cases=[]
        cases.extend(bank[k,p] for k,p in stage)
        stamp=clock()
        report=teach(cases)
        work[key]=duration(stamp)
        reports[key]=report
        save(out/(key+".json"),report)
        print(key,report["reads"],report["adaptive"],work[key],flush=True)
    require(len(cases)==len(history)==2160,"invalid final schedules")
    actors=models(reports)
    scores=dict(original=assess(actors,history),balanced=assess(actors,cases))
    save(out/"comparisons.json",scores)
    save(out/"program.json",reports["stage-5"]["adaptive"])
    save(timing,work)
    for key,score in scores.items():
        print(key,{k:v["total"] for k,v in score.items()},flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("results/read-store"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
