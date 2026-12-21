"""A locked test of integer decisions on modulated signals and 2D grids."""
from dataclasses import asdict
from hashlib import sha256,sha512
from math import sqrt
from pathlib import Path
from random import Random
from time import process_time,perf_counter
import argparse

from .prediction import Prediction,simplex,boundary
from .response_solver import real,threshold
from .rounding import frame,nearest
from .adjacent import chain
from .adjacent_signals import Sensors
from .marginal_controls import SINGLE,actors,previous,older,identity
from .scan import check
from .scan_search import read,save
from verification.prediction import verify


FAMILIES=("cycle","surface")
PROFILES=("standard","unequal","shift")
PORTFOLIO=("residual","phase-0.75","first-1.25","uniform-0.5","quadratic","inverse","peak","distance")
PRIORS=dict(uniform=None,residual="residual",phase="phase-0.75",energy="quadratic",
            initial="learn-0-101",middle="learn-192-101",final=SINGLE,ridge="ridge-0.01")
SEARCH=(*PRIORS,"random","portfolio")
BUDGET=8
CAP=4096


def experiments(seed,fixture=False):
    check(len(seed)==40 and all(x in "0123456789abcdef" for x in seed),"full seed revision")
    for level in (range(2) if fixture else range(6)):
        for s in ((3,4,5) if fixture else range(4,9)):
            field=sha512(f"{seed}/array/{level}/{s}".encode("ascii")).digest()
            for kind in FAMILIES:
                degree=(level+1 if fixture else 2*level+4 if kind=="cycle" else level+3)
                extra=()
                if kind=="surface":
                    core=simplex(degree)
                    for i in range(s):
                        options=boundary(core+extra)
                        extra+=options[field[i]%len(options)],
                raw=sha512(f"{seed}/{kind}/{level}/{s}/errors".encode("ascii")).digest()
                for profile in PROFILES:
                    target=2 if profile=="shift" else 1
                    p=(3 if target==2 else 2) if kind=="cycle" else 0
                    q=degree//3 if p else 0
                    template=Prediction(kind,degree,s,target,p,q,extra)
                    noise=tuple(8+j%13 for j in raw[:template.n+1]) if profile=="unequal" else ()
                    item=Prediction(kind,degree,s,target,p,q,extra,noise)
                    key=f"{kind}-{degree:02}-{s:02}-{profile}"
                    yield key,item


def ordering(labels,key):
    return sorted(labels,key=lambda name:sha256(f"{key}/{name}".encode()).digest())


def manifest(root,seed,fixture,labels,keys):
    files=["algofoundry/"+name+".py" for name in (
        "prediction","response_solver","round_space","rounding","round_joint","round_model",
        "adjacent","adjacent_data","adjacent_model","adjacent_signals","marginal","marginal_source",
        "train_marginal","marginal_controls","marginal_trial","round_sparse","scan","scan_search")]
    files+=["verification/prediction.py","verification/round_proof.py","model/marginal.json",
            "model/marginal.safetensors","model/round.json","model/round-joint.json",
            "model/round-short.json","docs/adjacent-model.md","docs/adjacent-plan.md",
            "docs/marginal-freeze.md","docs/prediction.md"]
    sources=[p for group in ("marginal-fit","marginal-source") for p in
             sorted((root/group).glob("*.json"))]+[root/"marginal-controls.json",
             root/"adjacent-pilots/phases.json",root/"round-fit/learn-101.json"]
    return dict(seed=seed,fixture=fixture,policies=sorted(labels),cases=list(keys),
                search=list(SEARCH),budget=BUDGET,subproblems=CAP,
                files={p:identity(p) for p in files},
                records={str(p.relative_to(root)):identity(p) for p in sources})


def provide(sensors,k,item,means,y,actor,tree=False):
    if actor is None or actor.kind=="phase":
        raw,v,d=item.alternatives(means)
        value=None if actor is None else actor(raw)
        new=y
    else:
        raw,new,v,d=sensors.options(k,item,means,y,actor.kind in ("mixture","closed"))
        value=None if tree else actor(raw)
    if tree:
        return (.5 if actor is None else float(actor.probability(raw))),new,v,d
    return value,new,v,d


def play(schedule,sensors,actor):
    means,path=schedule
    y=sensors.root
    v=[None]*len(path)
    chosen=[]
    if actor.kind=="memory":
        actor.law.clear()
    for k,item in enumerate(path[:-1]):
        j,y2,options,child=provide(sensors,k,item,means,y,actor)
        chosen.append(j)
        if actor.kind!="phase":
            y=y2[j]
        v[item.label]=options[j]
        means=child[j]
    v[path[-1].label]=nearest(means[0],path[-1].den)
    return v,chosen


def test(opt,C,v,choices):
    x=opt.spec.construct(v,C)
    cost=opt.spec.test(x,C)
    return dict(coords=v,choices=choices,cost=cost,success=cost<=C*opt.limit)


def effort(history,priors,scored):
    paths=[tuple(v["choices"]) for v in history]
    return dict(visits=sum(map(len,paths)),prefixes=len({p[:i] for p in paths for i in range(len(p))}),
                prior_calls=priors,scored=scored,terminal=len(paths),unique=len(set(paths)))


def adaptive(opt,C,schedule,sensors,engine):
    """Evaluate a prior only once per visited prefix. No complete filter cache."""
    table={}
    output=[]
    s=opt.spec.size
    R=C*opt.real
    slack=C*opt.limit-R
    for _ in range(min(BUDGET,1<<(s-1))):
        u,path=schedule
        y=sensors.root
        choices=()
        v=[None]*s
        trail=[]
        for k,item in enumerate(path[:-1]):
            if choices not in table:
                p,moves,values,children=provide(sensors,k,item,u,y,engine,True)
                table[choices]=(p,moves,values,children,[0,0],[0.,0.])
            p,moves,values,children,visits,total=table[choices]
            def score(i):
                if visits[i]==1<<(s-2-k):
                    return -1.
                mean=total[i]/visits[i] if visits[i] else 0.
                return round(mean+1.4*(p if i else 1-p)*sqrt(1+sum(visits))/(1+visits[i]),12)
            j=int(score(1)>score(0))
            check(score(j)>=0,"exhausted prefix")
            trail.append((visits,total,j))
            choices+=(j,)
            v[item.label]=values[j]
            u=children[j]
            if engine is not None:
                y=moves[j]
        v[path[-1].label]=nearest(u[0],path[-1].den)
        trial=test(opt,C,v,choices)
        output.append(trial)
        reward=1./(1.+float((trial["cost"]-R)/slack))
        for visits,total,j in trail:
            visits[j]+=1
            total[j]+=reward
    return dict(work=effort(output,len(table),len(table) if engine is not None else 0),history=output)


def search(opt,C,schedule,sensors,policy,name,key):
    if name in PRIORS:
        return adaptive(opt,C,schedule,sensors,policy.get(PRIORS[name]))
    s=opt.spec.size
    count=min(1<<(s-1),BUDGET)
    results=[]
    if name=="random":
        for index in Random(key).sample(range(1<<(s-1)),count):
            v=[None]*s
            u,path=schedule
            trail=[]
            for k,step in enumerate(path[:-1]):
                i=(index>>(s-2-k))&1
                trail.append(i)
                t=step.options(u)[i]
                v[step.label]=t
                u=step.child(u,t)
            v[path[-1].label]=nearest(u[0],path[-1].den)
            results.append(test(opt,C,v,trail))
    elif name=="portfolio":
        for rule in PORTFOLIO[:count]:
            v,trail=play(schedule,sensors,policy[rule])
            results.append(test(opt,C,v,trail))
    else:
        raise ValueError(name)
    return dict(work=effort(results,0,count*(s-1) if name=="portfolio" else 0),history=results)


def trial(seed,key,spec,models,older_models):
    cpu,wall=process_time(),perf_counter()
    positive,root=real(spec)
    base=frame(positive)
    timing=dict(geometry=[process_time()-cpu,perf_counter()-wall],actors={},agents={})
    cpu,wall=process_time(),perf_counter()
    solution=threshold(positive,root,max_subproblems=CAP)
    timing["threshold"]=[process_time()-cpu,perf_counter()-wall]
    result=dict(key=key,spec=asdict(spec),reference=solution,actors={},agents={},
                initial_pivots=root.pivots)
    if solution["status"]!="success":
        return result,timing
    cpu,wall=process_time(),perf_counter()
    result["proof_nodes"]=verify(solution["proof"])
    timing["verification"]=[process_time()-cpu,perf_counter()-wall]
    C=1<<solution["proof"]["bits"]
    cpu,wall=process_time(),perf_counter()
    schedule=chain(base,C)
    sensors=Sensors.make(positive,C,schedule)
    timing["sensitivities"]=[process_time()-cpu,perf_counter()-wall]
    result["order"]=sensors.order
    for name in ordering([*models,*older_models],f"{seed}/{key}/one"):
        cpu,wall=process_time(),perf_counter()
        if name in older_models:
            row=older(positive,base,C,name,older_models[name])
            row.pop("x")
        else:
            actor=models[name]
            coords,trail=play(schedule,sensors,actor)
            row=test(positive,C,coords,trail)
            if name=="memory":
                row.update(comparisons=actor.law.comparisons,matches=actor.law.matches)
        timing["actors"][name]=[process_time()-cpu,perf_counter()-wall]
        result["actors"][name]=row
    check(list(result["actors"]["order-smallest"]["coords"])==
          list(result["actors"]["distance"]["coords"]) and
          not any(result["actors"]["distance"]["choices"]),"smallest-first baseline")
    for name in ordering(SEARCH,f"{seed}/{key}/multi"):
        cpu,wall=process_time(),perf_counter()
        curve=search(positive,C,schedule,sensors,models,name,f"{seed}/paths/{key}")
        timing["agents"][name]=[process_time()-cpu,perf_counter()-wall]
        if name in PRIORS and name!="uniform":
            first=curve["history"][0]
            check(list(first["coords"])==list(result["actors"][PRIORS[name]]["coords"]),
                  "prior did not reproduce its first choice")
        result["agents"][name]=curve
    return result,timing


def run(root,cache,seed,out,cost=None,fixture=False,resume=False):
    cpu,wall=process_time(),perf_counter()
    models=actors(root,cache)
    older_models=previous(root)
    check(set(PORTFOLIO)<=set(models) and all(r is None or r in models for r in PRIORS.values()),
          "unregistered strategy")
    cases=dict(experiments(seed,fixture))
    check(len(cases)==(36 if fixture else 180) and len(models)+len(older_models)==120,
          "wrong comparison dimensions")
    inputs=manifest(root,seed,fixture,[*models,*older_models],cases)
    for folder in (out,cost):
        if folder:
            folder.mkdir(exist_ok=resume,parents=True)
            save(folder/"inputs.json",inputs)
    if cost and not (cost/"setup.json").exists():
        save(cost/"setup.json",dict(cpu=process_time()-cpu,wall=perf_counter()-wall))
    for i,(name,spec) in enumerate(cases.items(),1):
        path=out/(name+".json")
        if resume and path.exists() and (not cost or (cost/path.name).exists()):
            r=read(path)
            check(r["key"]==name and Prediction.parse(r["spec"])==spec,"stale experiment")
            if cost:
                check(read(cost/path.name)["sha256"]==identity(path),"stale clock")
            continue
        r,t=trial(seed,name,spec,models,older_models)
        save(path,r)
        if cost:
            save(cost/path.name,dict(t,sha256=identity(path)))
        print(i,name,r["reference"]["status"],sum(v["success"] for v in r["actors"].values()),
              flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
