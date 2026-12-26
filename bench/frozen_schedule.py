"""Resource-bounded execution of the pinned 12-case language controller.

Two CPU workers share one model and immutable cached instructions.
Every application of the controller still uses bench.qwen_policy.batch
on the original ordered group, with a separate task and log per case.
Do not run another writer against this set of output files.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor,as_completed
from copy import copy
import json
import numpy as np
from os import environ
from pathlib import Path
from time import perf_counter,process_time,thread_time

from bench.field_trial import (BATCH,Engine,Model,SHA256,Task,batch,digest,
                               prepare_problem,read,require,save,suite)


class DiskLayers(list):
    def __init__(self,root):
        self.root=Path(root)
    def append(self,pack):
        result=[]
        for j,original in enumerate(pack):
            if not original.ndim==2:
                result.append(original)
                continue
            file=self.root/f"layer-{len(self):02d}-{j}.npy"
            if not file.exists():
                np.save(file,original,allow_pickle=False)
            fixed=np.load(file,allow_pickle=False,mmap_mode="r")
            require(fixed.dtype==original.dtype and fixed.shape==original.shape and
                    np.array_equal(fixed,original),"projection differs")
            result.append(fixed)
        super().append(tuple(result))

class Mapped(Model):
    def __init__(self,path,folder):
        self.folder=folder
        super().__init__(path)
    @property
    def layers(self):
        return self.stored
    @layers.setter
    def layers(self,initial):
        require(not initial,"expected incremental construction")
        self.stored=DiskLayers(self.folder)

def clock():
    return thread_time(),perf_counter()


def total():
    return process_time(),perf_counter()


def elapsed(a,b):
    return dict(cpu=b[0]-a[0],wall=b[1]-a[1])


def schedule(seed,root,timing,fixture,compare):
    entries=list(suite(seed,fixture))
    spec=read(root/"run.json")
    require(spec["seed"]==seed and spec["fixtures"]==fixture and spec["batch"]==BATCH==12
            and spec["frozen"]==SHA256 and spec["keys"]==[x["key"] for x in entries],
            "wrong experiment, model, or batch")
    if not compare:
        for f,h in spec["files"].items():
            require(digest(f)==h,"different study inputs "+f)
    pending=[]
    logs=root/"frozen"
    timers=timing/"frozen" if timing else None
    for i in range(0,len(entries),BATCH):
        part=entries[i:i+BATCH]
        name=f"{i//BATCH:03}.json"
        output=logs/name
        if compare:
            require(output.is_file(),"missing comparison batch")
        elif output.exists() or (timers/name).exists():
            require(output.is_file() and (timers/name).is_file(),"incomplete batch "+name)
            require(set(read(output))=={a["key"] for a in part} and
                    read(timers/name)["digest"]==digest(output),"modified batch "+name)
            continue
        group=[]
        for item in part:
            key=item["key"]
            row=read(root/"cases"/(key+".json"))
            require(row["key"]==key and row["spec"]==json.loads(json.dumps(item["spec"])) and row["status"]=="success",
                    "incomplete reference "+key)
            group.append((key,item["spec"],row["reference"]["bits"]))
        pending.append((name,group))
    return pending


def run_one(shared,group):
    local=copy(shared)
    require(local.issued==local.padded==local.queries==0,"counter leaked across workers")
    stamp=clock()
    originals=[Task(prepare_problem(spec)[0],bits) for _,spec,bits in group]
    middle=clock()
    answers=batch(local,originals)
    done=clock()
    report=dict(setup=elapsed(stamp,middle),time=elapsed(middle,done),tokens=local.issued,
                padded=local.padded,prompts=local.queries)
    return {k:v for (k,_,_),v in zip(group,answers,strict=True)},report


def process(shared,pending,root,timing,workers,compare):
    if not pending:
        return dict(files=[],time={"cpu":0.0,"wall":0.0})
    if not compare:
        (root/"frozen").mkdir(parents=True,exist_ok=True)
        (timing/"frozen").mkdir(parents=True,exist_ok=True)
    start=total()
    names=[]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(run_one,shared,group):name for name,group in pending}
        try:
            for future in as_completed(futures):
                name=futures[future]
                output,report=future.result()
                file=root/"frozen"/name
                if compare:
                    # Equality of the archived representation includes every
                    # pair of floating-point logits and all switch decisions.
                    reference=json.dumps(output,sort_keys=True,separators=(",",":"))+"\n"
                    require(file.read_bytes()==reference.encode(),"different comparison "+name)
                else:
                    timer=timing/"frozen"/name
                    require(not file.exists() and not timer.exists(),"concurrent output "+name)
                    save(file,output)
                    save(timer,dict(report,digest=digest(file)))
                names.append(name)
                print(name,"matched" if compare else "processed",len(output),"cases",flush=True)
        except BaseException:
            for future in futures:
                future.cancel()
            raise
    return dict(files=sorted(names),time=elapsed(start,total()))


def run(model,root,timing,seed,workers,fixture=False,comparison=None,compare_only=False,
        mapped=None,reverse=False,subset=None):
    require(all(environ.get(k)=="1" for k in ("VECLIB_MAXIMUM_THREADS","OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS")),"set numerical libraries to one worker")
    require(workers in (1,2),"one or two workers")
    pending=schedule(seed,root,timing,fixture,compare_only)
    if subset:
        pending=[(k,g) for k,g in pending if all(tag.startswith(subset+"-") for tag,_,_ in g)]
        names=read(root/"run.json")["keys"]
        require(all(len(set(k.split("-")[0] for k in names[i:i+BATCH]))==1
                    for i in range(0,len(names),BATCH)),"domain split crosses a batch")
    if reverse:
        pending.reverse()
    if not pending:
        print("All selected batches verified",flush=True)
        return
    start=total()
    if mapped:
        mapped.mkdir(parents=True,exist_ok=True)
        network=Mapped(model,mapped)
    else:
        network=Model(model)
    shared=Engine(network)
    load=elapsed(start,total())
    if comparison:
        reference=schedule("fixtures",comparison,None,True,True)
        proof=process(shared,reference,comparison,None,workers,True)
        print("Fixture and original controller identical",proof,flush=True)
    if compare_only:
        print(process(shared,pending,root,None,workers,True),flush=True)
        return
    timing.mkdir(parents=True,exist_ok=True)
    slot=len(list(timing.glob("qwen-load-*.json")))
    mark=timing/f"qwen-load-{slot:03}.json"
    receipt=timing/f"concurrent-{slot:03}.json"
    require(not mark.exists() and not receipt.exists(),"existing receipt")
    save(mark,dict(cost=load,prefix=shared.common,model=SHA256,starts_at=pending[0][0]))
    info=process(shared,pending,root,timing,workers,False)
    save(receipt,dict(info,workers=workers,model=SHA256,clock="per-worker thread CPU and overall process CPU",
                      comparison=proof if comparison else None))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--workers",type=int,choices=(1,2),default=2)
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--comparison",type=Path)
    p.add_argument("--compare-only",action="store_true")
    p.add_argument("--mapped",type=Path,help="private directory for verified read-only layer files")
    p.add_argument("--subset",choices=("heat","aperture"))
    p.add_argument("--reverse",action="store_true",help="reverse the original whole-batch order")
    run(**vars(p.parse_args()))
