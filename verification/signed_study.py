"""Audit all signed-study proposals and measurements in a separate process.

Inputs are the public seed, checkpoints, physical certificates and
the frozen model's two digit logits per prompt. Reconstruct the
prompts, choices, integer filters and incurred work without importing
the experiment, actor or training implementation.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from math import isfinite
from pathlib import Path
import json
import runpy

here=Path(__file__).parent
f=runpy.run_path(str(here/"frontier.py"))
s=runpy.run_path(str(here/"signed_fields.py"))
v=f["field"]
check,read,token=(f[k] for k in ("check","read","token"))
PRIOR=("initial","trained","intervention","retry-only","knn","portfolio","random",
       "puct-uniform","puct-ridge","puct-marginal","puct-evolved",
       "discrepancy-uniform","discrepancy-ridge","discrepancy-marginal","discrepancy-evolved")
LANGUAGE="7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa"


def roster(folder,test):
    track=read(folder/"binary.json")["stages"]
    result={"frontier":track[-1]["chosen"],"frontier-initial":f["INIT"]}
    result.update({f"after-{j+1}":item["chosen"] for j,item in enumerate(track[:-1])})
    result["only-keep"]=dict(f["INIT"],keep=result["frontier"]["keep"])
    result["only-finish"]=dict(f["INIT"],finish=result["frontier"]["finish"])
    for name in (f["METHODS"][1:3] if test else f["METHODS"][1:]):
        result["frontier-"+name]=read(folder/(name+".json"))["stages"][-1]["chosen"]
    if not test:
        check(result["frontier"]==read("model/frontier.json"),"primary model")
    return dict(rankers=result,fingerprint=token(result),
                agents=list(result)+list(PRIOR)+["beam-%02d"%i for i in range(18)])


def case(ref):
    geo=s["system"](ref["spec"])
    record=dict(ref,spec=dict(ref["spec"],size=len(geo[-1])))
    return f["Replay"](record,world=v["marg"]["start"](ref,geo))


def fixed(obj,index):
    pending=[()]
    for _ in range(obj.h):
        rows={q+(i,):obj.expand(q)[3][i][index] for q in pending for i in (0,1)}
        pending=sorted(rows,key=lambda i:(rows[i],i))[:2]
    return pending


def inspect(ref,models,legacy,weights,memory,seed,key,record,frozen):
    task=case(ref)
    agent=f["Independent"](task)
    check(record["key"]==key and record["models"]==models["fingerprint"] and
          set(record["runs"])==set(models["agents"]),"local roster")
    for name,item in record["runs"].items():
        if name in PRIOR:
            v["replay"](task,name,item,legacy,memory,seed,key,weights)
        else:
            if name in models["rankers"]:
                log=f["Book"](agent,key)
                codes=f["walk"](log,models["rankers"][name])
                check(len(log.visited)==2*task.h-1,"rank expansion")
                paths=[f["path"](i) for i in codes]
            else:
                paths=fixed(task,int(name.split("-")[1]))
            check(v["history"](task,paths)==item["trials"],"trajectory "+name+"/"+key)
            v["work"](task,item,True)
    prompts=2*v["check_frozen"](task,frozen)
    return dict(proposals=sum(len(q["trials"]) for q in (*record["runs"].values(),frozen)),
                prompts=prompts,distinct=len(task.outcomes))


def pull(out,timing,folder,key):
    name=folder+"/"+key+".json"
    data=(out/name).read_bytes()
    t=read(timing/name)
    check(t.pop("checksum")==sha256(data).hexdigest(),"receipt mismatch")
    return json.loads(data),t


def timer(value):
    check(set(value)=={"wall","cpu"} and all(type(z) in (float,int) and isfinite(z) and z>=0
          for z in value.values()),"negative clock")


def evaluate(seed,out,timing,folder):
    tiny=seed=="signed-fixture"
    keys=list(s["keys"](tiny))
    manifest=read(out/"run.json")
    generated=[dict(key=k,spec=s["regenerate"](seed,k)) for k in keys]
    check(manifest==dict(seed=seed,fixtures=tiny,keys=keys,tasks=token(generated),
                         language=LANGUAGE,batch=12,precision_cap=50000),"study configuration")
    models=roster(folder,tiny)
    check(models==read(out/"models.json"),"model integrity")
    legacy=v["model_prior"]()
    weights=v["weights"]()
    memory=v["np"].asarray(read("results/field-memory.json"),dtype=v["np"].int64)
    check(memory.shape==(1423,20) and abs(memory).max()<=1000000,"retrieval table")
    total=Counter()
    for foldername,expected in (("reference",keys),("local",keys),
                        ("language",[f"{j:03}" for j in range(len(keys)//12)])):
        for root in out,timing:
            check({p.stem for p in (root/foldername).glob("*.json")}==set(expected),"missing receipt")
    for i in range(0,len(keys),12):
        names=keys[i:i+12]
        lang,t=pull(out,timing,"language",f"{i//12:03}")
        check(set(lang)==set(names),"language records")
        timer(t["setup"])
        timer(t["time"])
        check(t["padded"]>=t["tokens"]>=t["prompts"]>=0,"token receipts")
        prompts=0
        for key,item in zip(names,generated[i:i+12],strict=True):
            doc,z=pull(out,timing,"reference",key)
            check(doc["key"]==key and doc["proof"]["spec"]==item["spec"],"equations")
            check(doc["nodes"]==s["verify"](doc["proof"]) and doc["work"]["continuous"]<=50000,
                  "precision work or certificate")
            for entry in ("prepare","search","verify"):
                timer(z[entry])
            record,times=pull(out,timing,"local",key)
            check(set(times["agents"])==set(models["agents"]),"timed agents")
            timer(times["setup"])
            for c in times["agents"].values():
                timer(c)
            result=inspect(doc["proof"],models,legacy,weights,memory,seed,key,record,lang[key])
            total.update(result)
            prompts+=result["prompts"]
            total["lower_nodes"]+=doc["nodes"]
        check(prompts==t["prompts"],"prompt count")
        total["tokens"]+=t["tokens"]
        print(i+12,"signed inputs audited",flush=True)
    return dict(seed=seed,actors=len(models["agents"])+1,cases=len(keys),counts=total)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--timing",required=True,type=Path)
    p.add_argument("--folder",type=Path,default=Path("results/frontier"))
    p.add_argument("--report",required=True,type=Path)
    args=vars(p.parse_args())
    dest=args.pop("report")
    doc=evaluate(**args)
    print(doc,flush=True)
    with dest.open("x") as stream:
        json.dump(doc,stream,sort_keys=True,separators=(",",":"))
        stream.write("\n")
