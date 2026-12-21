"""Retrospective comparison of sufficient gains with certified minimum depths.

The depth and any witness from a reference enter only after all algorithms
have produced their results. Timings are separate from deterministic outputs.
"""
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse

from algofoundry.envelope import Envelope,bits
from algofoundry.envelope_fast import construct,RULES
from algofoundry.feedback import geometry,construct as certify
from algofoundry.round_space import exchange,Request
from algofoundry.round_model import Actor
from algofoundry.rounding import frame,proposal
from algofoundry.scan_search import read,save
from algofoundry.scan import check


SOURCES=("algofoundry/round_space.py","algofoundry/envelope.py","algofoundry/envelope_fast.py",
         "algofoundry/feedback.py","algofoundry/round_model.py","algofoundry/rounding.py",
         "model/round.json","bench/envelope.py")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def cases(root,earlier=False):
    for group in ("short-proofs","section-proofs"):
        paths=sorted((root/group).glob("*.json"))
        check(len(paths)==(20 if group=="short-proofs" else 60),"prior case count")
        for path in paths:
            row=read(path)
            name="derivative" if not row["future"] else "forecast" if row["future"]==[1] else "block"
            k,n=row["k"],row["n"]
            check(path.stem.startswith(name+"-"),"earlier study")
            yield path,Request(name,k,n-k,noise=tuple(row["noise"])),row["bits"]
    if not earlier:
        panel=root/"round-panel"
        manifest=read(panel/"inputs.json")
        check(not manifest["fixture"] and len(manifest["cases"])==210,"final case count")
        for case in manifest["cases"]:
            path=panel/(case+".json")
            row=read(path)
            yield path,Request.parse(row["spec"]),row["threshold"]["bits"]


def trial(spec,model,target=None):
    clocks={}
    def timed(name,f,*args):
        start=process_time(),perf_counter()
        result=f(*args)
        clocks[name]=dict(cpu=process_time()-start[0],wall=perf_counter()-start[1])
        return result
    opt=timed("exchange",exchange,spec)
    env=timed("rays",Envelope.from_optimum,opt)
    standard=timed("identity",env.independent)
    plans={"box":standard}
    for h in RULES:
        plans[h]=timed(h,construct,env,h)
    best,meta=timed("optimal",env.optimal)
    plans["optimal"]=best
    check(all(x.required>=best.required for x in plans.values()),"better than optimum")
    answers={}
    for tag,plan in plans.items():
        answers[tag]=timed("round-"+tag,certify,env,plan)
    answers["ordinary"]=timed("round-ordinary",certify,env,standard,True)
    for tag in ("ordinary","box","savings","optimal"):
        answers["cube-"+tag]=timed("cube-"+tag,certify,env,plans.get(tag,standard),tag=="ordinary",True)
    def conditional():
        bound=env.every_squared()
        depth=bits(bound,True)
        result=proposal(opt,frame(opt),1<<depth,model)
        check(result["success"],"violated all-orders bound")
        return dict(squared=str(bound),bits=depth,**result)
    answers["every"]=timed("every",conditional)
    meta["lower_power"]=str(meta["lower_power"])
    tight={}
    if target is not None:
        # Supply only the reference depth, after choosing all plans.
        for label,plan in plans.items():
            tight[label]=timed("tight-"+label,env.apply,plan,1<<target)
    return dict(geometry=geometry(env),table=meta,methods=answers,tight=tight),clocks


def run(root,out,cost=None,earlier=False,resume=False):
    model=Actor.load()
    tasks=list(cases(root,earlier))
    ids={path.stem:digest(path) for path,spec,a in tasks}
    check(len(ids)==len(tasks),"duplicate task label")
    manifest=dict(inputs=ids,sources={p:digest(p) for p in SOURCES},earlier=earlier)
    if resume:
        check(read(out/"inputs.json")==manifest,"changed inputs")
    out.mkdir(parents=True,exist_ok=resume)
    save(out/"inputs.json",manifest)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
        save(cost/"inputs.json",manifest)
    for i,(path,spec,target) in enumerate(tasks,1):
        dest=out/path.name
        if resume and dest.exists() and (not cost or (cost/path.name).exists()):
            old=read(dest)
            check(Request.parse(old["geometry"]["spec"])==spec and old["minimum"]==target,
                  "resume mismatch")
            if cost:
                check(read(cost/path.name)["digest"]==digest(dest),"stale clocks")
            continue
        result,clocks=trial(spec,model,target)
        if target is not None:
            check(all(r["bits"]>=target for r in result["methods"].values()),"below true minimum")
        save(dest,dict(result,minimum=target,key=path.stem))
        if cost:
            save(cost/path.name,dict(digest=digest(dest),times=clocks))
        if i%10==0:
            print(i,path.stem,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--earlier",action="store_true")
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
