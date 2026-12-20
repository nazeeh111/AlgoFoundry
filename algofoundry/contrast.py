"""Can the source transition be selected without any optimization labels?"""
from collections import Counter
from math import comb
from pathlib import Path
from time import process_time,perf_counter
import argparse
import numpy as np

from .aggregate import CODES,all_outputs,complete,optimize,replay,shapes
from .compress import write
from .edits import CODES as TARGET, certify
from .sharing import projection
from .train_edits import SEEDS,fit


def projection_table(mask):
    return sorted({tuple(map(int,c[1:3])) for c in CODES[mask]})


def report(values):
    return dict(any=projection_table(values>0),best=projection_table(values==values.max()),
                highest=int(values.max()),histogram={str(k):n for k,n in Counter(values.tolist()).items()})


def dispersion():
    # No access to action labels, task optima, or the files of any prior fit.
    indices=[projection(*c.tolist()) for c in CODES]
    total=np.zeros(len(CODES),dtype=np.int64)
    rows=[]
    prefixes={}
    first=None
    pairs=0
    for n,form,links in shapes():
        edges=complete(n,links)
        outputs=all_outputs(n,edges)[0][:,indices]
        scores=np.zeros(len(CODES),dtype=np.int64)
        count=0
        for w in range(len(edges)+1):
            ids=[i for i in range(len(outputs)) if i.bit_count()==w]
            count+=comb(len(ids),2)
            y=outputs[ids]
            pos=y.sum(axis=0,dtype=np.int64)
            scores+=pos*(len(ids)-pos)
            if first is None:
                # If anything differs within a group it differs from the first member.
                distinct=np.flatnonzero(np.any(y!=y[0],axis=1))
                if len(distinct):
                    i=int(distinct[0])
                    diff=y[0]!=y[i]
                    first=dict(n=n,shape=form,weight=w,masks=[ids[0],ids[i]],
                               distinguish=int(diff.sum()),transitions=projection_table(diff))
        total+=scores
        pairs+=count
        rows.append(dict(n=n,shape=form,pairs=count,**report(scores)))
        prefixes[str(n)]=dict(pairs=pairs,**report(total))
    return dict(first=first,rows=rows,prefixes=prefixes,scores=total.tolist(),pairs=pairs),total


def train(out):
    result,scores=dispersion()
    write(out/"dispersion.json",result)
    for r in result["rows"]:
        print(r["n"],r["shape"],r["pairs"],r["highest"],"any",r["any"],"best",r["best"],flush=True)
    print("first",result["first"],"prefix",result["prefixes"]["5"],flush=True)
    winners=scores==scores.max()
    runs=[optimize(winners[None,:],[1],[0],seed) for seed in SEEDS]
    write(out/"learn.json",runs)
    return runs


def evaluate(runs,out):
    # Only here do we use ground truth or the new target task.
    from .train_edits import acquire,catalogue
    xs,trees,pools,pred=catalogue()
    models={}
    rows=[]
    for r in runs:
        source=r["versions"][-1]
        code=tuple(source["code"])
        models[str(source["seed"])]=code
        t=code[1:3]
        trial=acquire(xs,"given",pred,pools["given"],t)
        run=fit(trial,source["seed"],source["logits"][1:3])
        works=bool(run["history"]) and certify(tuple(run["versions"][-1]["code"]))["exact"]
        print("selected",source["seed"],code,r["history"][0]["match"],"transfer",works,flush=True)
        rows.append(dict(trial=trial,target=run,exact=works))
    useful=sorted({c[:2] for c in TARGET if certify(c)["exact"]})
    data=dict(reuse=replay(models),fits=rows,useful=useful)
    write(out/"test.json",data)
    print(data["reuse"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/contrast"))
    p.add_argument("--timings",type=Path)
    args=p.parse_args()
    t=process_time(),perf_counter()
    args.out.mkdir(parents=True,exist_ok=True)
    models=train(args.out)
    elapsed=process_time()-t[0]
    evaluate(models,args.out)
    if args.timings:
        write(args.timings,dict(fit_cpu=elapsed,total_cpu=process_time()-t[0],elapsed=perf_counter()-t[1]))
