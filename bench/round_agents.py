"""Charged eight-proposal feedback agents and interleaved complete solves."""
from math import sqrt,factorial
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import random
import numpy as np

from algofoundry.scan_search import read,save
from algofoundry.scan import check
from algofoundry.rounding import frame,features,choose
from algofoundry.round_model import scores,Actor
from algofoundry.round_sparse import Sparse
from algofoundry.round_space import Request,exchange
from algofoundry.round_exact import threshold,polytope
from algofoundry.round_trial import identity,ordered,experiments,attempt,Extension,bounds_record
from algofoundry.section_model import Rule
from verification.round_proof import verify

BUDGET=8
PORTFOLIO=("tournament","smallest","exposed","worst","minimax","mean","easiest","first")
AGENTS=("uniform","initial","middle","final","short","tournament","random","portfolio")
TIMED=("corner","mrv-span","section","initial","final","short","tournament","quadratic","joint","defer")


def actors(src):
    stages=read(src/"round-fit/learn-101.json")["checkpoints"]
    return dict(joint=Extension(Actor(read("model/round-joint.json")["weights"]),"joint"),
                defer=Extension("tournament","defer"),
                initial=Actor(stages["0"]),middle=Actor(stages["192"]),final=Actor(stages["288"]),
                short=Sparse(read("model/round-short.json")["weights"]),uniform="first",
                tournament="tournament",quadratic="quadratic",section=Rule.load())


def distribution(actor,current):
    n=len(current.labels)
    if n==1:
        return [1.]
    if isinstance(actor,Actor):
        x=np.asarray(features(current),dtype=np.float64)
        logits,_=scores(actor.w,x)
        logits=np.rint(1.e6*logits)*.5e-6
        p=np.exp(logits-logits.max())
        return (p/p.sum()).tolist()
    if actor=="first":
        return [1./n]*n
    # Analytic and sparse rules get the same total probability on
    # the preferred coordinate. The other half is spread uniformly.
    best=choose(current,actor)
    return [(.5 if i==best else 0.)+.5/n for i in range(n)]


def guided(opt,f,C,actor,count):
    records={}
    results=[]
    spec=opt.spec
    reference=C*opt.real
    for _ in range(count):
        state=f.at_gain(C)
        order=()
        coords=[0]*spec.size
        path=[]
        while state.labels:
            n=len(state.labels)
            if order not in records:
                records[order]=[distribution(actor,state),[0]*n,[0.]*n]
            p,visits,value=records[order]
            def priority(j):
                average=value[j]/visits[j] if visits[j] else 0.
                bonus=1.4*p[j]*sqrt(1+sum(visits))/(1+visits[j])
                return round(average+bonus,12)
            candidates=[j for j in range(n) if visits[j]<factorial(n-1)]
            check(candidates,"order repeated")
            action=max(candidates,key=priority)
            axis=state.labels[action]
            path.append((order,action))
            order+=(axis,)
            coords[axis],state=state.take(action)
        x=spec.construct(coords,C)
        cost=spec.test(x,C)
        check(cost>=reference,"impossible excess")
        reward=1./(1.+float((cost-reference)/(C*opt.limit-reference)))
        for prefix,j in path:
            _,visits,total=records[prefix]
            visits[j]+=1
            total[j]+=reward
        results.append(dict(order=order,coords=coords,cost=cost,success=cost<=C*opt.limit))
    check(len(set(r["order"] for r in results))==count,"duplicate order in tree search")
    return results,len(records)


def compare(name,opt,gain,model,seed):
    f=frame(opt)
    results={}
    prices={}
    count=min(BUDGET,factorial(opt.spec.size))
    for label in ordered(AGENTS,seed+"/search/"+name):
        cpu,wall=process_time(),perf_counter()
        if label in ("portfolio","random"):
            history=[]
            rng=random.Random(f"{seed}/orders/{name}")
            seen=set()
            for i in range(count):
                state=f.at_gain(gain)
                order=[]
                coords=[0]*opt.spec.size
                if label=="random":
                    while True:
                        path=tuple(rng.sample(state.labels,len(state.labels)))
                        if path not in seen:
                            seen.add(path)
                            break
                while state.labels:
                    j=(state.labels.index(path[len(order)]) if label=="random"
                       else choose(state,PORTFOLIO[i]))
                    axis=state.labels[j]
                    coords[axis],state=state.take(j)
                    order.append(axis)
                x=opt.spec.construct(coords,gain)
                cost=opt.spec.test(x,gain)
                history.append(dict(order=order,coords=coords,cost=cost,success=cost<=opt.limit*gain))
            nodes=sum(len(t["order"]) for t in history)
        else:
            history,nodes=guided(opt,f,gain,model[label],count)
        prices[label]=dict(cpu=process_time()-cpu,wall=perf_counter()-wall)
        results[label]=dict(history=history,nodes=nodes)
    return results,prices


def fresh(spec,name,actors):
    spec=replace(spec)  # no cached properties shared across timed solves
    cpu,wall=process_time(),perf_counter()
    opt=exchange(spec)
    region=polytope(opt)
    moment,now=process_time(),perf_counter()
    actor=actors.get(name,name)
    if name in ("section","corner","mrv-span"):
        out=threshold(region,actor)
    else:
        f=None if name=="quadratic" else frame(opt)
        out=threshold(region,"corner",fast=lambda gain:attempt(opt,f,gain,actor))
    return out,dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall,
                    continuation_cpu=process_time()-moment,continuation_wall=perf_counter()-now)


def interleave(tag,spec,agents,seed,expected):
    rows=[]
    runs={}
    for repeat in range(3):
        for label in ordered(TIMED,f"{seed}/timed/{tag}/{repeat}"):
            r,price=fresh(spec,label,agents)
            if r["status"]=="success":
                check(expected["bits"]==r["bits"],"different bit threshold")
                verify(dict(expected["proof"],x=r["x"]))
            check(label not in runs or r==runs[label],"different outcome on repetition")
            runs[label]=r
            rows.append(dict(label=label,repeat=repeat,**price))
    return runs,rows


def validate_panel(src,meta):
    files,records=bounds_record(src)
    check(files==meta["files"] and records==meta["records"],"stale policy or research inputs")


def run(src,panel,out,cost,timing,resume):
    start,when=process_time(),perf_counter()
    meta=read(panel/"inputs.json")
    validate_panel(src,meta)
    seed=meta["seed"]
    fixtures=meta["fixture"]
    cases={key:s for key,s in experiments(seed,fixtures)
           if not timing or key.endswith("-standard") and (fixtures or s.size==7)}
    agents=actors(src)
    inputs=dict(panel=identity(panel/"inputs.json"),seed=seed,timing=timing,
                cases={name:identity(panel/(name+".json")) for name in cases},
                budget=BUDGET,agents=AGENTS,timed=TIMED,portfolio=PORTFOLIO)
    for path in (out,cost):
        if path is not None:
            path.mkdir(parents=True,exist_ok=resume)
            save(path/"inputs.json",inputs)
    if cost and not (cost/"setup.json").exists():
        from algofoundry.guard_runtime import runtime
        save(cost/"setup.json",dict(cpu=process_time()-start,wall=perf_counter()-when,runtime=runtime()))
    elif cost:
        from algofoundry.guard_runtime import runtime
        check(read(cost/"setup.json")["runtime"]==runtime(),"runtime drift")
    for name,spec in cases.items():
        file=name+".json"
        record=read(panel/file)
        if resume and (out/file).exists() and (not cost or (cost/file).exists()):
            prior=read(out/file)
            check(prior["key"]==name and prior["ref"]==inputs["cases"][name],"stale comparison")
            continue
        check(Request.parse(record["spec"])==spec,"specification drift")
        target=record["threshold"]
        info=dict(key=name,ref=inputs["cases"][name],bits=target["bits"])
        if target["bits"] is None:
            rows={}
            times={}
        elif timing:
            rows,times=interleave(name,spec,agents,seed,target)
        else:
            started,wall=process_time(),perf_counter()
            opt=exchange(spec)
            rows,times=compare(name,opt,1<<target["bits"],agents,seed)
            times["inclusive"]=dict(cpu=process_time()-started,wall=perf_counter()-wall)
            for label,actor in (("initial","learn-0-101"),("middle","learn-192-101"),
                                ("final","learn-288-101"),("short","short-2"),
                                ("tournament","tournament"),("uniform","first")):
                check(list(rows[label]["history"][0]["order"])==record["methods"][actor]["order"],
                      "different first order")
        save(out/file,dict(**info,rows=rows))
        if cost:
            save(cost/file,dict(**info,measurements=times))
        print(name,info["bits"],len(rows),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,default=Path("results"))
    p.add_argument("--panel",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--timing",action="store_true")
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
