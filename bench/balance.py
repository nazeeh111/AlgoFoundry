"""A running fixed-order lower bound and a sharp physical construction."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path

from algofoundry.balance import Monitor,instance,parameters,physical,polarity,rounded
from algofoundry.dispatch import ERROR,Q,lookup,thresholds
from algofoundry.query_order import Plan
from algofoundry.response_solver import real
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import Task,require

CASES=((1,11),(3,11),(5,13),(7,11),(13,16),(63,11),(65,11))
GRID=(1,3,5,7,13,31,61,63,65,67,95,127,191,255,511,1023,4095)


def monitor(w):
    records={}
    totals={}
    for family in ("heat","aperture"):
        stats=Counter()
        for key in read("results/fields/run.json")["keys"]:
            if not key.startswith(family+"-"):
                continue
            item=read(f"results/read-transfer/{key}.json")
            task=read(f"results/fields/cases/{key}.json")
            mu=F(task["reference"]["real"])*(1<<task["reference"]["bits"])
            bounds=thresholds(mu,mu*F(task["spec"]["tolerance"]))
            meter=Monitor()
            for obs,code in zip(item["stored"],item["verdict"],strict=True):
                value,n,_=w.infer(obs.__getitem__,bounds)
                meter.accept(value,n)
                require(("?" if value is None else str(int(value)))==code,"deployment verdict")
            summary=meter.report()
            exact=item["actors"]["oracle"]["total"]
            require(summary["paid"]==item["actors"]["stage-5"]["total"] and
                    summary["lower"]<=exact,"inconsistent billed cost")
            summary.update(oracle=exact)
            records[key]=summary
            stats.update(summary)
            stats.update({"scaled_"+k:v*(256//item["paths"]) for k,v in summary.items()})
            stats["exact"]+=int(summary["lower"]==exact)
            stats["positive"]+=int(summary["saved"]>0)
            stats["negative"]+=int(summary["saved"]<0)
        totals[family]=stats
    return dict(tasks=records,totals=totals)


def check_task(h,d,w):
    data=instance(h,d)
    opt,_=real(data)
    task=Task(opt,d)
    m,r,mu,b=parameters(h,d)
    require(opt.real*m==mu and task.sensors.order==list(range(h+1)),"real optimum or order")
    limits=thresholds(mu,b)
    if h<=7:
        paths=product((0,1),repeat=h)
    else:
        paths=[(1,)*k+(0,)*(h-k) for k in (h//2,h//2+1,0,h)]
    rows=[]
    for p in paths:
        k=sum(p)
        exact=physical(h,d,k)
        fetch=lookup(task,p)
        error=max(abs(v*Q-fetch(i)) for i,v in enumerate(exact))
        require(error<=ERROR,"rounding drift")
        answer,reads,_=w.infer(fetch,limits)
        z=task.submit(p)
        require(answer==z.success==(2*k<h) and z.cost==mu+k*(m-1) and
                z.coords==tuple(r-i for i in p)+(2*r,),"formula or price")
        require(reads==2+int(2*k<h and fetch(2)>w.cut),"cost law")
        rows.append(dict(path="".join(map(str,p)),cost=z.cost,first=fetch(2),
                         max_error=str(error),reads=reads))
    return dict(h=h,bits=d,budget=str(b),optimum=mu,cases=rows)


def compressed(h,d,w):
    """Each Hamming class has a common curve before sensor rounding."""
    m,r,mu,b=parameters(h,d)
    gates=thresholds(mu,b)
    reset=replace(w,cut=Q)
    fixed=Plan((2,11,3,0,1,4,5,6,7,8,9,10),None,None,(),())
    passed=conditional=static=extra=0
    wrong=[]
    for k in range(h+1):
        values=rounded(h,d,k)
        bill=[]
        for method in (w,reset,fixed):
            result,n,_=method.infer(values.__getitem__,gates)
            require(result is (2*k<h),"wrong compressed verdict")
            bill.append(n)
        over=int(k*2<h and values[2]>w.cut)
        require(bill==[2+over,2,2+int(2*k>h)],"incorrect access cost")
        if over:
            wrong.append(k)
        mass=comb(h,k)
        passed+=mass*int(k*2<h)
        conditional+=mass*bill[0]
        static+=mass*bill[-1]
        extra+=mass*over
    n=1<<h
    require(passed==n//2 and static==2*n+n//2 and conditional==2*n+extra,"cost identity")
    require((extra>0)==(h>=65),"transfer limit")
    return dict(h=h,bits=d,charged=conditional,adaptive_min=2*n,fixed_min=static,
                three_reads=extra,first_weight=wrong[0] if wrong else None)


def run(out,timing):
    costs={}
    plan=Plan.load(read("model/read-order.json"))
    require(plan.prefix==(2,) and plan.low[0]==11 and plan.high[:2]==(3,6)
            and plan.cut==9841811,"different reader")
    tick=clock()
    numbers=monitor(plan)
    costs["stream"]=duration(tick)
    print("stream",numbers["totals"],flush=True)
    cases=[]
    for h,d in CASES:
        tick=clock()
        record=check_task(h,d,plan)
        cases.append(record)
        costs[f"solver-{h}"]=duration(tick)
        print(h,len(record["cases"]),costs[f"solver-{h}"],flush=True)
    tick=clock()
    grid=[]
    for h in GRID:
        grid.append(compressed(h,11,plan))
        print("weights",h,grid[-1]["first_weight"],flush=True)
    costs["classes"]=duration(tick)
    save(out,dict(**numbers,pairs=polarity(),instruments=cases,grouped=grid))
    save(timing,costs)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
