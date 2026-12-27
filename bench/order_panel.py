"""Compare ways of discovering the same empirical minimizer by binary trials.

The learner sees only anonymous schedule columns and a single-case
callable. The price table, input files and calibration certificates
stay on the evaluation side of this interface.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.trial_priority import contest,descriptors,learn,schedule,DIM
from algofoundry.two_attempts import require
from .centering_data import digest
from .trial_training import source,TIE


def samples(folder,part):
    paths=sorted(folder.glob("*.json"))
    require(len(paths)==(12 if part=="pilot" else 84),"incomplete collection")
    for path in paths:
        item=read(path)
        key=item["name"]
        require(path.stem==key and ("2013-03"<=key[:7]<="2013-08")== (part=="pilot"),
                "wrong period")
        rows=item["traces"]
        labels=[]
        for r,x in zip(rows,item["calibration"],strict=True):
            labels.append([x["pay"][j]>x["limit"] for j in r["programs"]])
        yield key,rows,labels


def predictive(rows,labels):
    data=[(i,j,int(v)) for i,vals in enumerate(labels) for j,v in enumerate(vals)]
    w=learn([descriptors(schedule(x)) for x in rows],data)
    return dict(weights=w,source=digest(rows),answers=digest(data),labels=len(data),
                failures=sum(x[-1] for x in data))


def fit_controls(pilot,out,timing):
    stamp=clock()
    rows,labels,_=source(Path("results/centering"))
    history=predictive(rows,labels)
    old=duration(stamp)
    stamp=clock()
    records=[]
    prices=[]
    for _,g,p in samples(pilot,"pilot"):
        records+=g
        prices+=p
    local=predictive(records,prices)
    measured=duration(stamp)
    doc=dict(history=history,local=local)
    save(out,doc)
    save(timing,dict(source=digest(doc),history=old,local=measured))
    print(history,local)


def registry(root,part):
    trained=read(root/"train.json")
    fitting=read(root/"fit.json")
    extra=read(root/"controls.json")
    require(trained["features"]==fitting["features"],"coefficient order")
    methods={"hash":"hash","impact":"impact","batch":"hash"}
    for j,stage in enumerate(trained["stages"],1):
        methods[f"direct-{j}"]=stage["weights"]
    for j,stage in enumerate(fitting["stages"],1):
        methods[f"predict-{j}"]=stage["weights"]
    methods["shuffled"]=fitting["shuffled"]
    methods["reverse"]=[-x for x in methods["direct-4"]]
    methods["full-predict"]=extra["history"]["weights"]
    if part!="source":
        methods["local-predict"]=extra["local"]["weights"]
    for j in range(1,DIM):
        for s,v in (("up",1),("down",-1)):
            methods[f"{s}-{j:02}"]=[v*int(i==j) for i in range(DIM)]
    return methods


def run_blind(problems,purchase,settings,seed):
    """One cold fit, with no per-task information left over from earlier actors."""
    rule,batch=settings
    result=contest(problems,purchase,rule,batch=batch,seed=seed)
    path=[q for step in result["history"] for q in step["queries"]]
    require(len(path)==len({(i,j) for i,j,_ in path})==result["queries"],"duplicate payment")
    return dict(weights=result["weights"],loss=result["loss"],path=path,
                simulations=result["simulations"])


def instance(rows,labels,methods,seed):
    stripped=[schedule(r) for r in rows]
    def priority(name):
        return sha256((seed+"/actor/"+name).encode()).digest()
    times={}
    results={}
    def price(i,j):
        require(0<=i<len(labels) and 0<=j<len(labels[i]),"invalid test")
        return labels[i][j]
    for agent in sorted(methods,key=priority):
        config=methods[agent],(len(rows) if agent=="batch" else 1)
        stamp=clock()
        results[agent]=run_blind(stripped,price,config,seed)
        times[agent]=duration(stamp)
    policy=results["hash"]["weights"]
    value=results["hash"]["loss"]
    paths={}
    for name,r in results.items():
        require(r["weights"]==policy and r["loss"]==value,"inconsistent guide")
        paths[name]=dict(path=r["path"],simulations=r["simulations"])
    return dict(weights=policy,loss=value,actors=paths),times


def experiment(part,root,inputs,seed,out,timing):
    if part=="study":
        from tools.air_lock import verify
        verify(seed)
        require(root.resolve()==Path("results/experiment-order").resolve(),"frozen model folder")
    start=clock()
    methods=registry(root,part)
    if part=="source":
        require(seed==TIE,"source tie order")
        rows,labels,ids=source(Path("results/centering"))
        data=[(str(j),[rows[i] for i in g],[labels[i] for i in g]) for j,g in enumerate(ids)]
    else:
        require(part=="pilot" and seed=="development" or
                part=="study" and len(seed)==40 and all(c in "0123456789abcdef" for c in seed),
                "seed mismatch")
        data=list(samples(inputs,part))
    info=dict(actors=methods,part=part,seed=seed,source=digest(data),episodes=[k for k,_,_ in data])
    load=duration(start)
    out.mkdir(exist_ok=True,parents=True)
    timing.mkdir(exist_ok=True,parents=True)
    save(out/"registry.json",info)
    signature=digest(info)
    if not (timing/"registry.json").exists():
        save(timing/"registry.json",dict(check=signature,load=load))
    counts=Counter()
    for key,rows,labels in data:
        dest=out/(key+".json")
        costs=timing/(key+".json")
        if costs.exists():
            doc=read(dest)
            require(doc["registry"]==signature and digest(doc)==read(costs)["check"],"changed case")
        else:
            result,times=instance(rows,labels,methods,seed+"/"+key)
            doc=dict(result,registry=signature,episode=key)
            save(dest,doc)
            save(costs,dict(check=digest(doc),actors=times))
        counts.update({method:len(d["path"]) for method,d in doc["actors"].items()})
        print(part,key,"complete",flush=True)
    if part!="study":
        print(sorted(counts.items(),key=lambda p:p[1]))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("part",choices=("controls","source","pilot","study"))
    p.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    p.add_argument("--inputs",type=Path)
    p.add_argument("--seed")
    for name in ("out","timing"):
        p.add_argument("--"+name,type=Path,required=True)
    q=p.parse_args()
    if q.part=="controls":
        fit_controls(q.inputs,q.out,q.timing)
    else:
        experiment(**vars(q))
