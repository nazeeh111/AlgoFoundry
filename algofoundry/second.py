"""Learn on pairs that a prior model failed to separate in its hidden histogram."""
from collections import defaultdict
from math import comb
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json
import numpy as np

from .aggregate import CODES,INDEX,all_outputs,complete,objective,optimize,replay,shapes
from .compress import write
from .contrast import report
from .fold import decode
from .sharing import projection
from .train_edits import SEEDS

METHODS=("hidden","answer","initial","roles","repeat","runner","continue")


def index(code):
    return int(np.ravel_multi_index(code,(2,6,4,2,2,2,2,6)))


def hidden_index(code):
    return projection(*code)//96


def census(keys,outputs,cache):
    """Exact unordered-pair dispersion by disjoint equivalence classes."""
    groups=defaultdict(list)
    for j,key in enumerate(keys):
        groups[key].append(j)
    signature=tuple(tuple(g) for g in groups.values() if len(g)>1)
    if signature not in cache:
        scores=np.zeros(len(CODES),dtype=np.int64)
        size=0
        for g in signature:
            size+=comb(len(g),2)
            pos=outputs[list(g)].sum(axis=0,dtype=np.int64)
            scores+=pos*(len(g)-pos)
        cache[signature]=size,scores
    return signature,cache[signature]


def scan(checkpoints):
    indices=[projection(*c.tolist()) for c in CODES]
    initial=[decode(t["versions"][0]["logits"]) for t in checkpoints]
    final=[decode(t["versions"][-1]["logits"]) for t in checkpoints]
    spec=[(seed,k) for seed in SEEDS for k in METHODS[:5]]
    total={key:np.zeros(len(CODES),dtype=np.int64) for key in spec}
    pairs={key:0 for key in spec}
    panels=[]
    for n,shape,inner in shapes():
        edges=complete(n,inner)
        outputs,histograms=all_outputs(n,edges)
        outputs=outputs[:,indices]
        base=[i.bit_count() for i in range(len(outputs))]
        role=[(w,(i&((1<<len(inner))-1)).bit_count()) for i,w in enumerate(base)]
        cache={}
        stats={}
        same=[]
        for seed,c0,c in zip(SEEDS,initial,final,strict=True):
            def joint(code):
                return [(w,*row) for w,row in zip(base,histograms[:,hidden_index(code)].tolist())]
            answer=[(w,a) for w,a in zip(base,outputs[:,index(c)].tolist())]
            keys=dict(hidden=joint(c),answer=answer,initial=joint(c0),roles=role,repeat=base)
            ids={}
            for k,features in keys.items():
                sig,(size,counts)=census(features,outputs,cache)
                ids[k]=sig
                total[seed,k]+=counts
                pairs[seed,k]+=size
                if k=="hidden" and seed==SEEDS[0]:
                    stats=dict(pairs=size,**report(counts))
            same.append(ids["roles"]==ids["hidden"])
        panels.append(dict(n=n,shape=shape,same=same,hidden=stats))
        print(n,shape,stats["pairs"],stats["highest"],stats["any"],same,flush=True)
    return panels,total,pairs


def continued(first,mask):
    w=np.concatenate(first["logits"])
    m,v=np.zeros_like(w),np.zeros_like(w)
    losses=[]
    for t in range(1,97):
        loss,g=objective(w,mask)
        losses.append(loss)
        m=.9*m+.1*g
        v=.999*v+.001*g*g
        w-=.12*(m/(1-.9**t))/(np.sqrt(v/(1-.999**t))+1e-8)
    rows=[w[i:j].tolist() for i,j in zip(INDEX,INDEX[1:])]
    code=decode(rows)
    rec=dict(architecture="AF-fold-1",seed=first["seed"],code=list(code),logits=rows,steps=192)
    history=dict(j=0,answer=1,remaining=int(mask.sum()),loss=losses,
                 after=objective(w,mask)[0],match=bool(mask[index(code)]))
    return dict(versions=[first,rec],history=[history])


def train(first,out):
    checkpoints=json.loads((first/"learn.json").read_bytes())
    panels,totals,pairs=scan(checkpoints)
    scores={}
    runs={}
    for i,seed in enumerate(SEEDS):
        by_seed={}
        fits={}
        for name in METHODS:
            reference={"continue":"hidden","runner":"repeat"}.get(name,name)
            values=totals[seed,reference]
            level=np.unique(values)[-2] if name=="runner" else values.max()
            winners=values==level
            selected=continued(checkpoints[i]["versions"][-1],winners) if name=="continue" else (
                      optimize(winners[None,:],[1],[0],seed))
            fits[name]=selected
            if name in METHODS[:5]:
                by_seed[name]=dict(pairs=pairs[seed,name],**report(values),scores=values.tolist())
            print(seed,name,"score",int(level),"settings",int(winners.sum()),
                  "fit",selected["versions"][-1]["code"],selected["history"][0]["match"],flush=True)
        scores[seed]=by_seed
        runs[seed]=fits
    write(out/"scores.json",dict(panels=panels,by_seed=scores))
    write(out/"learn.json",runs)
    return runs


def evaluate(runs,out):
    from .train_edits import acquire,catalogue,fit
    from .edits import certify
    xs,_,pools,pred=catalogue()
    models={}
    results={}
    for seed,by_name in runs.items():
        results[seed]={}
        for name,result in by_name.items():
            source=result["versions"][-1]
            code=tuple(source["code"])
            models[f"{name}-{seed}"]=code
            trial=acquire(xs,"given",pred,pools["given"],code[1:3])
            learned=fit(trial,seed,source["logits"][1:3])
            ok=bool(learned["history"]) and certify(tuple(learned["versions"][-1]["code"]))["exact"]
            results[seed][name]=dict(trial=trial,run=learned,exact=ok)
    print("exact", {k:sum(int(row[k]["exact"]) for row in results.values()) for k in METHODS},flush=True)
    write(out/"charges.json",results)
    write(out/"reuse.json",replay(models))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/contrast"))
    p.add_argument("--out",type=Path,default=Path("build/second"))
    p.add_argument("--timings",type=Path)
    a=p.parse_args()
    t0,start=process_time(),perf_counter()
    a.out.mkdir(parents=True,exist_ok=True)
    learned=train(a.src,a.out)
    t1=process_time()
    evaluate(learned,a.out)
    if a.timings:
        write(a.timings,dict(train_cpu=t1-t0,total_cpu=process_time()-t0,elapsed=perf_counter()-start))
