"""Calibrate a new pair of instruments and run isolated frozen agents.

The reference search, language model and local competitors have
different files. None is given an output of any competitor.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor,as_completed
from copy import copy
from hashlib import sha256
import json
from pathlib import Path

from algofoundry.frontier import INITIAL,Ranker,propose
from algofoundry.influence import fresh
from algofoundry.response_solver import real,threshold
from algofoundry.signed_fields import SignedField,suite
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require,Task
from verification.signed_fields import verify
from .field_agents import Panel,beam,extract
from .frozen_schedule import Engine,Model,Mapped,BATCH,SHA256,batch,total,elapsed
from .frozen_schedule import clock as threadtime
from .frontier_training import METHODS

LEGACY=("initial","trained","intervention","retry-only","knn","portfolio","random",
        "puct-uniform","puct-ridge","puct-marginal","puct-evolved",
        "discrepancy-uniform","discrepancy-ridge","discrepancy-marginal","discrepancy-evolved")
MAIN="frontier"
CORE=("binary","mixed","binary-direct")
LIMIT=50000


def norm(row):
    return json.loads(json.dumps(row))


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def paths(out,timing,folder):
    pair=out/folder,timing/folder
    for root in pair:
        root.mkdir(parents=True,exist_ok=True)
    return pair


def prior(file,receipt):
    if receipt.exists():
        require(file.exists() and read(receipt)["checksum"]==sha256(file.read_bytes()).hexdigest(),
                "missing or changed experiment")
        return read(file)
    return None


def record(file,receipt,data,work):
    save(file,data)
    save(receipt,dict(work,checksum=sha256(file.read_bytes()).hexdigest()))


def calibrate(items,out,timing):
    root,watch=paths(out,timing,"reference")
    for j,r in enumerate(items,1):
        key=r["key"]
        a=root/(key+".json")
        b=watch/a.name
        result=prior(a,b)
        if result is None:
            t=clock()
            opt,basis=real(SignedField.parse(r["spec"]))
            prep=duration(t)
            t=clock()
            z=threshold(opt,basis,max_subproblems=LIMIT)
            search=duration(t)
            require(z["proof"] is not None,"precision not resolved for "+key)
            t=clock()
            checked=verify(norm(z["proof"]))
            record(a,b,dict(key=key,proof=z["proof"],work=z["work"],nodes=checked),
                   dict(prepare=prep,search=search,verify=duration(t)))
        else:
            require(result["key"]==key and result["proof"]["spec"]==r["spec"],"changed task")
        if j%12==0:
            print("references",j,flush=True)


def available(items,out,timing):
    # Present only the bit depth and independently regenerated task.
    for r in items:
        f=r["key"]+".json"
        value=prior(out/"reference"/f,timing/"reference"/f)
        require(value is not None and value["key"]==r["key"] and
                value["proof"]["spec"]==r["spec"],"incomplete reference panel")
        yield dict(r,bits=value["proof"]["bits"])


def task(r):
    return Task(real(SignedField.parse(r["spec"]))[0],r["bits"])


def policies(folder,methods):
    book=read(folder/"binary.json")
    early=[Ranker.load(s["chosen"]) for s in book["stages"]]
    require(len(early)==7,"source checkpoints")
    trained=early[-1]
    models={MAIN:trained,MAIN+"-initial":INITIAL}
    models.update({f"after-{j}":p for j,p in enumerate(early[:-1],1)})
    models["only-keep"]=Ranker(trained.keep,INITIAL.finish)
    models["only-finish"]=Ranker(INITIAL.keep,trained.finish)
    for mode in methods:
        if mode=="binary":
            continue
        row=read(folder/(mode+".json"))
        require(row["inputs"]==book["inputs"] and row["method"]==mode,"wrong ablation")
        models[MAIN+"-"+mode]=Ranker.load(row["stages"][-1]["chosen"])
    return models


def experiment(models):
    result={k:v.export() for k,v in models.items()}
    agents=list(models)+list(LEGACY)+[f"beam-{i:02}" for i in range(18)]
    require(len(set(agents))==len(agents),"name collision")
    return dict(rankers=result,fingerprint=digest(result),agents=agents)


def local(items,out,timing,seed,folder,tiny):
    tick=clock()
    panel=Panel(read("results/field-memory.json"))
    models=policies(folder,CORE if tiny else METHODS)
    actors=experiment(models)
    save(out/"models.json",actors)
    if not tiny:
        require(norm(models[MAIN].export())==read("model/frontier.json"),"wrong selected weights")
    if not (timing/"models.json").exists():
        save(timing/"models.json",duration(tick))
    folders=paths(out,timing,"local")
    for j,input_row in enumerate(items,1):
        key=input_row["key"]
        file,receipt=[a/(key+".json") for a in folders]
        old=prior(file,receipt)
        if old is not None:
            require(old["key"]==key and old["models"]==actors["fingerprint"],"local experiment changed")
            continue
        t=clock()
        proto=task(input_row)
        setup=duration(t)
        results={}
        times={}
        def priority(k):
            return sha256(f"{seed}/{key}/agent/{k}".encode()).digest()
        for name in sorted(actors["agents"],key=priority):
            t=clock()
            if name in LEGACY:
                result=panel.run(proto,name,seed,key)
            else:
                obj=fresh([proto])[0]
                stream=(propose(obj,models[name]) if name in models else
                        beam(obj,int(name.removeprefix("beam-"))))
                result=extract(obj,list(stream),{})
                require(result["prefixes"]==2*proto.h-1,"beam budget mismatch")
            times[name]=duration(t)
            results[name]=result
        require(not proto.log and not proto.nodes,"leaked trace")
        record(file,receipt,dict(key=key,models=actors["fingerprint"],runs=results),
               dict(setup=setup,agents=times))
        if j%12==0:
            print("local cases",j,flush=True)


def language(items,out,timing,weights,cache,workers):
    require(weights and weights.is_file(),"pinned GGUF required")
    paths1=paths(out,timing,"language")
    requests=[]
    require(len(items)%BATCH==0 and BATCH==12,"partial language batch")
    for j in range(0,len(items),BATCH):
        block=items[j:j+BATCH]
        f,r=[p/f"{j//BATCH:03}.json" for p in paths1]
        old=prior(f,r)
        if old is None:
            requests.append((f,r,block))
        else:
            require(sorted(old)==sorted(v["key"] for v in block),"language batch changed")
    if not requests:
        return
    start=total()
    if cache:
        cache.mkdir(exist_ok=True,parents=True)
    shared=Engine(Mapped(weights,cache) if cache else Model(weights))
    run_number=len(list(timing.glob("load-*.json")))
    begin=total()
    save(timing/f"load-{run_number:03}.json",dict(model=SHA256,work=elapsed(start,begin),
            incoming=[p.name for p,r,b in requests],workers=workers))
    def play(block):
        engine=copy(shared)
        require(engine.issued==engine.padded==engine.queries==0,"frozen state")
        t=threadtime()
        tasks=list(map(task,block))
        u=threadtime()
        scores=batch(engine,tasks)
        v=threadtime()
        return {item["key"]:result for item,result in zip(block,scores,strict=True)},dict(
            setup=elapsed(t,u),time=elapsed(u,v),tokens=engine.issued,padded=engine.padded,
            prompts=engine.queries)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs={pool.submit(play,block):(f,r) for f,r,block in requests}
        for future in as_completed(jobs):
            f,r=jobs[future]
            data,work=future.result()
            record(f,r,data,work)
            print("language",f.stem,flush=True)
    save(timing/f"finish-{run_number:03}.json",elapsed(begin,total()))


def run(seed,out,timing,phase,folder,weights,cache,workers):
    tiny=seed=="signed-fixture"
    tasks=norm(list(suite(seed,tiny)))
    n=24 if tiny else 384
    require(len({digest(r["spec"]) for r in tasks})==len(tasks)==n,"repeated specification")
    require(len({r["key"] for r in tasks})==n,"repeated key")
    out.mkdir(parents=True,exist_ok=True)
    timing.mkdir(parents=True,exist_ok=True)
    names=dict(seed=seed,fixtures=tiny,keys=[r["key"] for r in tasks],tasks=digest(tasks),
               language=SHA256,batch=BATCH,precision_cap=LIMIT)
    if phase=="reference":
        save(out/"run.json",names)
        calibrate(tasks,out,timing)
    else:
        require(read(out/"run.json")==names,"signed suite changed")
        items=list(available(tasks,out,timing))
        if phase=="local":
            local(items,out,timing,seed,folder,tiny)
        else:
            language(items,out,timing,weights,cache,workers)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("phase",choices=("reference","local","language"))
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--folder",type=Path,default=Path("results/frontier"))
    p.add_argument("--weights",type=Path)
    p.add_argument("--cache",type=Path)
    p.add_argument("--workers",type=int,choices=(1,2),default=2)
    run(**vars(p.parse_args()))
