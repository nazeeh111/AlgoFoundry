"""Calibration, blind local deployment and a separate frozen-model comparison.

Only statements and depths cross the calibration boundary. All fits are
already frozen. Directory arguments let each phase run separately with
only its own inputs present.
"""
from argparse import ArgumentParser
from copy import copy
from hashlib import sha256
from pathlib import Path
from algofoundry.center_fit import Guide,constant,optimize
from algofoundry.centering import UNIT,descriptors
from algofoundry.frontier import INITIAL,Ranker,propose
from algofoundry.instruments import Instrument,TRIAL,stream
from algofoundry.response_solver import real,threshold
from algofoundry.rounding import frame
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import Task,require
from .field_agents import Panel,beam,extract
from .frozen_schedule import Engine,Mapped,Model,SHA256,BATCH,batch
from .signed_study import digest,norm,paths,prior,record,LEGACY,LIMIT

ROOT = Path("results/centering")
PRIMARY = "learned"
ALTERNATIVES = ("fixed","dual","incident","opposite","permuted")
K = 7


def prepare(seed):
    suite = norm(list(stream(seed)))
    n = 24 if seed==TRIAL else 960
    require(len(suite)==len({r["key"] for r in suite})==n,"missing tasks")
    return suite


def calibrate(seed,out,timing):
    from verification.instruments import regenerate,verify
    items = prepare(seed)
    root,watch = paths(out,timing,"reference")
    data = []
    for j,item in enumerate(items,1):
        k,spec = item["key"],item["spec"]
        name = k+".json"
        require(spec==regenerate(seed,k),"inconsistent operator")
        value = prior(root/name,watch/name)
        if value is None:
            start = clock()
            opt,basis = real(Instrument.parse(spec))
            setup = duration(start)
            start = clock()
            solved = threshold(opt,basis,max_subproblems=LIMIT)
            elapsed = duration(start)
            require(solved["proof"] is not None,"calibration exceeded cap "+k)
            start = clock()
            checked = verify(norm(solved["proof"]))
            value = dict(key=k,nodes=checked,work=solved["work"],proof=norm(solved["proof"]))
            record(root/name,watch/name,value,dict(setup=setup,solve=elapsed,verify=duration(start)))
        require(value["key"]==k and value["proof"]["spec"]==spec,"changed input")
        data.append(dict(item,bits=value["proof"]["bits"]))
        if j%12==0:
            print("calibrated",j,flush=True)
    save(out/"inputs.json",dict(seed=seed,tasks=data))


def inputs(seed,path):
    data = read(path)
    expected = prepare(seed)
    require(set(data)=={"seed","tasks"} and data["seed"]==seed,"unexpected calibration fields")
    for r,s in zip(data["tasks"],expected,strict=True):
        require(type(r["bits"]) is int and 0<=r["bits"]<=80 and r==dict(s,bits=r["bits"]),
                "calibration disclosure")
    return data["tasks"]


def scores():
    learned = {}
    for stage in read(ROOT/"models"/"conditional.json")["stages"]:
        n = stage["n"]
        learned[PRIMARY if n==816 else f"after-{n}"] = Guide.load(stage["weights"])
    chosen = learned[PRIMARY]
    require(chosen.export()==read("model/centering.json"),"incorrect checkpoint")
    learned.update({name:Guide.load(read(ROOT/"models"/(name+".json"))["stages"][-1]["weights"])
                    for name in ALTERNATIVES})
    learned["witness"] = Guide.load(read(ROOT/"witness.json")["weights"])
    learned["swap"] = Guide(chosen.feature,chosen.threshold,chosen.high,chosen.low)
    learned["low-only"] = constant(chosen.low,UNIT)
    learned["high-only"] = constant(chosen.high,UNIT)
    for name,alpha in (("vertex",0),("half",UNIT//2),("centroid",UNIT),("double",2*UNIT)):
        learned[name] = constant(("incident",alpha),UNIT)
    learned["dual-one"] = constant(("dual",UNIT),UNIT)
    return learned


class Retrieval:
    """Use the exact same 5,292 calibration outcomes as the trained actor.

    Retrieve seven nearby problems and minimize the pessimistic sum of
    their costs for a constant action. Unobserved trials count as failures.
    """
    def __init__(self):
        rows = read(ROOT/"traces.json")
        fit = read(ROOT/"models"/"conditional.json")
        require(digest(rows)==fit["traces"],"changed retrieval inputs")
        self.rows = rows
        known = [{} for _ in rows]
        for stage in fit["stages"]:
            for r in stage["trace"]:
                for task,index,failed in r["asks"]:
                    require(index not in known[task],"duplicate retrieval label")
                    known[task][index] = failed
        self.curves = [[[(end,answers.get(i,1)*(1+answers.get(j,1))) for end,i,j in segments]
                        for segments in r["ranges"]] for r,answers in zip(rows,known,strict=True)]

    def select(self,features):
        def distance(i):
            return sum((v-features[k])**2 for k,v in self.rows[i]["features"].items())
        ids = sorted(range(len(self.rows)),key=distance)[:K]
        _,w,_,_ = optimize([self.rows[i] for i in ids],[self.curves[i] for i in ids],sensors=())
        return ids,w


def manifest(seed,data,guides):
    listing = list(guides)+["neighbors","frontier","frontier-initial"]+list(LEGACY)
    listing.extend("beam-%02d"%j for j in range(18))
    require(len(set(listing))==len(listing),"agent names")
    return dict(seed=seed,statements=digest(data),agents=listing,
                weights={k:w.export() for k,w in guides.items()},k=K,
                language=SHA256,order=[r["key"] for r in data])


def run_guide(w,opt,bits):
    seq = list(w.propose(opt,bits))
    h = opt.spec.size-1
    require(len(seq)==2-int(seq[0]["success"]) and
            all(len(r["path"])==h for r in seq),"guide budget")
    return dict(trials=seq,prefixes=2*h-1,distinct=len({tuple(r["coords"]) for r in seq}))


def local(seed,source,out,timing):
    data = inputs(seed,source)
    root,watch = paths(out,timing,"local")
    start = clock()
    guides = scores()
    retrieval = Retrieval()
    rank = {"frontier":Ranker.load(read("model/frontier.json")),"frontier-initial":INITIAL}
    legacy = Panel(read("results/field-memory.json"))
    book = manifest(seed,data,guides)
    if not (timing/"actors.json").exists():
        record(out/"actors.json",timing/"actors.json",book,dict(load=duration(start)))
    require(prior(out/"actors.json",timing/"actors.json")==book,"changed actors")
    fingerprint = digest(book)
    for i,r in enumerate(data,1):
        key,bits = r["key"],r["bits"]
        name = key+".json"
        old = prior(root/name,watch/name)
        if old is not None:
            require(old["key"]==key and old["registry"]==fingerprint,"different task")
            continue
        start = clock()
        opt = real(Instrument.parse(r["spec"]))[0]
        base = duration(start)
        runs,times = {},{}
        def priority(agent):
            return sha256((seed+"/"+key+"/order/"+agent).encode()).digest()
        for tag in sorted(book["agents"],key=priority):
            stamp = clock()
            if tag in guides:
                row = run_guide(guides[tag],opt,bits)
            elif tag=="neighbors":
                ids,w = retrieval.select(descriptors(frame(opt),1<<bits))
                row = dict(run_guide(w,opt,bits),neighbors=ids,weights=w.export())
            else:
                task = Task(opt,bits)
                if tag in LEGACY:
                    row = legacy.run(task,tag,seed,key)
                else:
                    iterator = propose(task,rank[tag]) if tag in rank else beam(task,int(tag[-2:]))
                    row = extract(task,list(iterator),{})
            times[tag] = duration(stamp)
            runs[tag] = row
        record(root/name,watch/name,dict(key=key,registry=fingerprint,runs=runs),
               dict(base=base,agents=times))
        if i%12==0:
            print("local",i,flush=True)


def frozen(seed,source,out,timing,weights,cache):
    """One designated layout per family, scale and size. Same two-attempt cap."""
    items = [r for r in inputs(seed,source) if r["key"].split("-")[-2]=="0"]
    require(len(items)==(24 if seed==TRIAL else 120) and BATCH==12,"language subset")
    root,watch = paths(out,timing,"language")
    todo = []
    for i in range(0,len(items),BATCH):
        block = items[i:i+BATCH]
        name = "%03d.json"%(i//BATCH)
        current = prior(root/name,watch/name)
        if current is None:
            todo.append((block,name))
        else:
            require(set(current)=={r["key"] for r in block},"different frozen batch")
    if not todo:
        return
    require(weights and weights.is_file(),"pinned language file required")
    if cache:
        cache.mkdir(exist_ok=True,parents=True)
    stamp = clock()
    shared = Engine(Mapped(weights,cache) if cache else Model(weights))
    load = duration(stamp)
    seq = len(list(timing.glob("load-*.json")))
    save(timing/f"load-{seq:03}.json",dict(weights=SHA256,prepare=load,files=[v for _,v in todo]))
    for block,name in todo:
        engine = copy(shared)
        require(engine.issued==engine.padded==engine.queries==0,"reused queries")
        stamp = clock()
        tasks = [Task(real(Instrument.parse(r["spec"]))[0],r["bits"]) for r in block]
        setup = duration(stamp)
        stamp = clock()
        values = batch(engine,tasks)
        elapsed = duration(stamp)
        data = {r["key"]:v for r,v in zip(block,values,strict=True)}
        record(root/name,watch/name,data,dict(setup=setup,inference=elapsed,
               prompts=engine.queries,tokens=engine.issued,padded=engine.padded))
        print("frozen",name,flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("reference","local","language"))
    p.add_argument("--seed",required=True)
    for name in ("out","timing","inputs","weights","cache"):
        p.add_argument("--"+name,type=Path,required=name in ("out","timing"))
    a=p.parse_args()
    if a.mode=="reference":
        calibrate(a.seed,a.out,a.timing)
    elif a.mode=="local":
        local(a.seed,a.inputs,a.out,a.timing)
    else:
        frozen(a.seed,a.inputs,a.out,a.timing,a.weights,a.cache)
