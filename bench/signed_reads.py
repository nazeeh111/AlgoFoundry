"""New domain test for the historical verifier policies.

Generate every terminal path, irrespective of the search outcomes.
Report conditional acquisition cost, never overall execution speed.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from algofoundry.dispatch import lookup,thresholds
from algofoundry.positive import caps,menu,run,usable
from algofoundry.query_order import Plan,proofs
from algofoundry.read_shift import extremes,lower
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require
from .fit_order import example_bank,models
from .read_transfer import baselines
from .signed_metrics import paired,FAMILIES
from .signed_study import paths,prior,record,task,available,suite,norm


def controllers():
    a=Plan.load(read("model/read-order.json"))
    b=Plan.load(read("results/proof-game.json")["actions"][1])
    c=Plan.load(read("results/read-order/balanced.json")["adaptive"])
    geometric=models({"stage-5":read("results/read-order/stage-5.json")})["analytic"]
    return dict(original=a,refit=b,balanced=c,analytic=geometric)


def source():
    bank=example_bank(Path("results/read-store"))
    return [(bank[k,p][0][2],bank[k,p][1],1)
            for batch in read("results/unpriced-sequence.json") for k,p in batch]


def one(key,problem,plans):
    start=clock()
    origin=problem.opt.real*problem.gain
    slack=origin*F(problem.opt.spec.tolerance)
    old=thresholds(origin,slack)
    new=caps(origin,slack,menu())
    count=1<<problem.h
    work={"limits":duration(start)}
    start=clock()
    paths=list(product(range(2),repeat=problem.h))
    store=[[fetch(i) for i in range(12)] for fetch in (lookup(problem,p) for p in paths)]
    work["store"]=duration(start)
    require(not problem.log,"unexpected trial")
    costs={}
    signs={}
    for name,w in plans.items():
        for v in ("base","full"):
            actor=v+"/"+name
            start=clock()
            if v=="base":
                bills=[w.infer(row.__getitem__,old) for row in store]
            else:
                bills=[run(w,row.__getitem__,new) for row in store]
            work[actor]=duration(start)
            costs[actor]=sum(t for y,t,k in bills)
            votes="".join("?" if y is None else str(int(y)) for y,t,k in bills)
            require(signs.setdefault(v,votes)==votes,"inconsistent same-library verdict")
    require(not problem.log,"unexpected early price")
    start=clock()
    actual=[problem.submit(p) for p in paths]
    work["all_prices"]=duration(start)
    start=clock()
    bills=[usable(x,new)[1] for x in store]
    costs["compulsory"]=sum(lower(t) for t in bills)
    costs["base/oracle"]=baselines(store,old)["oracle"]["total"]
    from algofoundry.query_order import unresolved,prefix_costs
    costs["full/oracle"]=prefix_costs(unresolved(bills,12).sum(axis=1))[-1][0]
    for j,r in enumerate(actual):
        for v,seq in signs.items():
            require(seq[j] in ("?",str(int(r.success))),"incorrect certificate")
    work["bounds"]=duration(start)
    return dict(key=key,paths=count,signs=signs,read=costs,store=store),work


def summarize(records,items):
    history=source()
    proof=read("results/read-order-check.json")["verified"]["stage-5"]
    out={}
    for family in FAMILIES:
        mass=Counter()
        raw=Counter()
        requested=Counter()
        total=0
        target=[]
        diffs={k:{} for k in ("refit","new_against_old","base_oracle","strong_oracle")}
        for value in items:
            key=value["key"]
            if not key.startswith(family+"-"):
                continue
            r=records[key]
            n=r["paths"]
            scale=256//n
            total+=n
            c=r["read"]
            raw.update(c)
            mass.update({k:u*scale for k,u in c.items()})
            for v,s in r["signs"].items():
                requested[v]+=s.count("?")
            for tag,v1,v2 in (("refit","full/refit","full/original"),
                              ("new_against_old","full/refit","base/original"),
                              ("base_oracle","base/oracle","base/original"),
                              ("strong_oracle","full/oracle","full/original")):
                diffs[tag][key]=(c[v1]-c[v2])*scale
            ref=read(Path(value["reference"]))
            price=F(ref["proof"]["real"])*(1<<value["bits"])
            thresholds1=thresholds(price,price*F(value["spec"]["tolerance"]))
            target.extend((x[2],proofs(x,thresholds1),scale) for x in r["store"])
        support=extremes(history,target,proof["optimal_gaps"],proof["adaptive"])
        require(support["best"]<=mass["base/original"]<=support["worst"] and
                mass["full/refit"]>=mass["compulsory"],"transfer bounds")
        out[family]=dict(cases=len(diffs["refit"]),paths=total,requests=requested,scaled=mass,raw=raw,
            original_range=support,lower_penalty=mass["compulsory"]-support["worst"],
            pairs={k:paired(s) for k,s in diffs.items()})
    criteria={k:all(t["pairs"][k]["passes"] for t in out.values()) for k in diffs}
    criteria["uniform_reversal"]=all(t["lower_penalty"]>0 for t in out.values())
    return dict(groups=out,criteria=criteria)


def collect(seed,root,time_root,out,timing):
    tasks=norm(list(suite(seed,seed=="signed-fixture")))
    require(read(root/"run.json")["seed"]==seed,"wrong inputs")
    items=list(available(tasks,root,time_root))
    plans=controllers()
    data={}
    cases,clocks=paths(out,timing,"cases")
    for j,r in enumerate(items,1):
        key=r["key"]
        filename=key+".json"
        r["reference"]=str(root/"reference"/filename)
        file,receipt=cases/filename,clocks/filename
        value=prior(file,receipt)
        if value is None:
            start=clock()
            obj=task(r)
            prepare=duration(start)
            value,work=one(key,obj,plans)
            record(file,receipt,value,dict(prepare=prepare,**work))
        require(value["key"]==key,"swapped ID")
        data[key]=value
        if j%24==0:
            print("stores",j,flush=True)
    start=clock()
    report=summarize(data,items)
    record(out/"summary.json",timing/"total.json",report,duration(start))
    print("finished",len(data),flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--seed",required=True)
    for k in ("root","time-root","out","timing"):
        p.add_argument("--"+k,required=True,type=Path)
    collect(**vars(p.parse_args()))
