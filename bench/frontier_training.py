"""Train from input specifications and depths alone.

Each run starts with empty books and its own measurements. Admission
logs train the directions. Further queries license an exact update and
are kept out of the admission log for future direction estimates.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from algofoundry.frontier import INITIAL,Tree,Ranker,LABELS
from algofoundry.precision_search import prepare_problem
from algofoundry.train_correction import (STAGES,COUNTS,clock,duration,
                                           prepare,read,save,split)
from algofoundry.train_frontier import step
from algofoundry.two_attempts import Task,require


FAMILIES=STAGES+(("heat",),("aperture",))
SIZES=COUNTS+(216,216)
METHODS=("binary","mixed","binary-direct","binary-all","continuous",
         "binary-reversed","inverted","shared","binary-last")


def strip(root):
    old=read(root/"correction-inputs.json")
    split(old)
    recent=[]
    for key in read(root/"fields/run.json")["keys"]:
        row=read(root/"fields/cases"/(key+".json"))
        require(row["key"]==key and row["status"]=="success","field case")
        recent.append(dict(key=key,spec=row["spec"],bits=row["reference"]["bits"]))
    return old+recent


def groups(data):
    require(len(data)==len({d["key"] for d in data})==sum(SIZES),"history size")
    require(all(set(d)=={"key","spec","bits"} for d in data),"unrequested evidence")
    split(data[:sum(COUNTS)])
    batches=[[r for r in data if r["spec"]["family"] in fs] for fs in FAMILIES]
    require(tuple(map(len,batches))==SIZES,"wrong batch counts")
    return batches


def problem(row):
    if row["spec"]["family"] in ("heat","aperture"):
        return Tree(Task(prepare_problem(row["spec"])[0],row["bits"]))
    return Tree(prepare(row))


def signature(value):
    return sha256(json.dumps(value,separators=(",",":"),sort_keys=True).encode()).hexdigest()


def train(data,method):
    variant,_,mode=method.partition("-")
    batches=groups(data)
    queue=list(range(len(batches)))
    if mode=="reversed":
        queue.reverse()
    elif mode=="last":
        queue=queue[-1:]
    elif mode=="all":
        batches=[sum(batches,[])]
        queue=[0]
    examples=[]
    model=INITIAL
    trees=[]
    stages=[]
    work=[]
    keys=[]
    for j in queue:
        tick=clock()
        items=batches[j]
        batch=[problem(item) for item in items]
        setup=duration(tick)
        keys.extend(item["key"] for item in items)
        tick=clock()
        model,log=step(trees,examples,model,batch,variant,mode=="direct")
        used=duration(tick)
        trace=log.pop("admission")
        queries=sum(len(t.log) for t in trees)
        expansions=sum(len(t.task.nodes) for t in trees)
        require(all(len(t.log)==t.task.submissions and len(t.rows)==2*len(t.task.nodes)
                    for t in trees),"unexpected observation")
        calls=dict(prices=queries,expansions=expansions)
        stages.append(dict(end=len(trees),trace=signature(trace),**calls,**log))
        work.append(dict(setup=setup,update=used,**calls))
        cert=log["certificate"]
        print(method,len(stages),len(trees),queries,expansions,
              [cert[k] for k in ("loss","x","y")] if cert else "direct",flush=True)
    books=[dict(key=k,prices=[[i,entry.cost] for i,entry in t.log.items()])
           for k,t in zip(keys,trees,strict=True)]
    out=dict(inputs=signature(data),method=method,columns=LABELS,stages=stages,
             records=books,admission=sum(2*t.h for t in trees),rows=len(examples))
    return out,work


def launch(inputs,out,timing,methods):
    data=read(inputs)
    out.mkdir(parents=True,exist_ok=True)
    timing.mkdir(parents=True,exist_ok=True)
    for method in methods:
        target=out/(method+".json")
        receipt=timing/target.name
        if receipt.exists():
            saved=read(target)
            require(saved["inputs"]==signature(data) and saved["method"]==method and
                    read(receipt)["output"]==signature(saved),"unexpected prior result")
            print(method,"complete receipt verified",flush=True)
            continue
        tick=clock()
        report,work=train(data,method)
        cost=duration(tick)
        save(target,report)
        save(receipt,dict(output=signature(report),stages=work,total=cost))
        print(method,"total",cost,flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--strip",type=Path,help="write only the training inputs and exit")
    parser.add_argument("--inputs",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--timing",type=Path)
    parser.add_argument("--methods",nargs="+",choices=METHODS,default=METHODS)
    a=parser.parse_args()
    if a.strip is not None:
        save(a.strip,strip(Path("results")))
    elif None in [a.inputs,a.out,a.timing]:
        parser.error("training requires --inputs, --out and --timing")
    else:
        launch(**{k:v for k,v in vars(a).items() if k!="strip"})
