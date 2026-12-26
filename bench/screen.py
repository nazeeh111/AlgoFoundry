"""Learn sparse readouts from the continuous learner's measured trajectories.

Then start a separate, empty-log audit. Conditional label cost and
the internal cost of estimating a response are reported separately.
"""
from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
from time import process_time

from algofoundry.anticipate import PrefixModel
from algofoundry.close_deletions import close
from algofoundry.convex import SENSORS,compile_bounds
from algofoundry.screen import measure,Gate,train,secants,canonical
from algofoundry.train_correction import prepare,clock,duration
from algofoundry.trace_fit import learn
from algofoundry.two_attempts import Segment,START,EXPLORE,require
from algofoundry.scan_search import read,save

WIDTHS=(1,2,3)
SOURCE=Path("results/correction-inputs.json")
HISTORY=Path("results/correction/fits/continuous")


def fit(source,history,out):
    t0=clock()
    data=read(source)
    tasks={item["key"]:prepare(item) for item in data}
    require(len(tasks)==len(data),"repeated task")
    work={"prepare":duration(t0)}
    store=[]
    learned={}
    for j in range(1,6):
        mark=clock()
        records=read(history/f"stage-{j}.json")
        for step in records["updates"]:
            for key,rows in step["new"].items():
                task=tasks[key]
                for v in rows:
                    path=tuple(map(int,v["path"]))
                    require(path not in task.log,"non-unique observation")
                    inputs=measure(task,path)
                    require(path not in task.log,"terminal measurement made during forecast")
                    actual=task.submit(path)
                    require(actual.cost==v["cost"] and list(actual.coords)==v["coords"],"wrong source")
                    store.append((inputs,actual.cost))
            require(len(store)==step["measure"]["measured"],"history length")
        work[f"observations-{j}"]=duration(mark)
        for width in WIDTHS:
            mark=clock()
            actor,details=train(store,width)
            name=f"stage-{j}-k{width}"
            learned[name]=actor
            save(out/(name+".json"),dict(model=actor.export(),history=details))
            work[name]=duration(mark)
            print(name,details["samples"],details["unresolved"],flush=True)
    return learned,work


def discovery(data,gate):
    start=clock()
    tasks=[prepare(item) for item in data]
    segment=Segment(START,EXPLORE)
    models=[PrefixModel(t.h,t.split,segment) for t in tasks]
    cost={"setup":duration(start)}
    books=[{} for _ in tasks]
    replies=[{} for _ in tasks]
    billed={}
    exits=[]
    times=[0.,0.,0.]
    def label(i,path):
        t=tasks[i]
        if path not in replies[i]:
            decided=None
            if gate:
                stamp=process_time()
                inputs=measure(t,path)
                mid=process_time()
                decided,called=gate.evaluate(inputs)
                times[0]+=mid-stamp
                times[1]+=process_time()-mid
                exits.append(called)
                require(path not in t.log,"terminal observation during inference")
            if decided is None:
                stamp=process_time()
                rec=t.submit(path)
                times[2]+=process_time()-stamp
                decided=rec.success
                billed.setdefault(data[i]["key"],[]).append(["".join(map(str,path)),rec.cost])
            replies[i][path]=decided
        return replies[i][path]
    def ask(i,x,y):
        return models[i].run(x,y,lambda p:label(i,p))
    tick=clock()
    fit,batches=learn(books,ask,capped=True)
    base=sum(map(len,replies))
    fits,extra=close(books,ask)
    cost["solve"]=duration(tick)
    cost["process_seconds"]=dict(zip(("readings","readout","prices"),times))
    require(all(b.keys()==d.keys() for b,d in zip(books,replies,strict=True)),"unlogged path")
    require(sum(len(t.log) for t in tasks)==sum(map(len,billed.values()))==sum(t.submissions for t in tasks),
            "unbilled measurement")
    paths=[[item["key"],[["".join(map(str,p)),flag] for p,flag in d.items()]]
           for item,d in zip(data,replies,strict=True)]
    report=dict(paths=paths,initial=base,total=sum(map(len,replies)),prefixes=sum(len(t.nodes) for t in tasks),
                readouts=sum(exits),measurements=len(exits),direct=billed,priced=sum(map(len,billed.values())),
                base=fit._asdict(),history=batches,closure=extra,
                fits=[[v.loss,v.chosen,v.counts,v.omitted_loss] for v in fits])
    return report,cost


def run(out,timing,source=SOURCE,history=HISTORY):
    out.mkdir(parents=True,exist_ok=False)
    folder=out/"fits"
    folder.mkdir()
    save(out/"program.json",asdict(compile_bounds(SENSORS,100)))
    models,work=fit(source,history,folder)
    methods={"blind":None,"secant":Gate(secants()),"complete":Gate(canonical())}
    methods.update({k:v for k,v in models.items() if k.startswith("stage-5")})
    reports={}
    data=read(source)
    for name,gate in methods.items():
        report,t=discovery(data,gate)
        print(name,report["priced"],"of",report["total"],"readouts",report["readouts"],flush=True)
        records={k:report.pop(k) for k in ("paths","fits","history","closure","base","total","initial","prefixes")}
        if not reports:
            save(out/"trials.json",records)
            shared=records
        else:
            require(shared==records,"different acquisition trajectory")
        reports[name]=report
        work[name]=t
    save(out/"billing.json",reports)
    save(timing,work)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--source",type=Path,default=SOURCE)
    p.add_argument("--history",type=Path,default=HISTORY)
    run(**vars(p.parse_args()))
