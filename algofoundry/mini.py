"""A small complete discovery run from graph inputs to a certified count rule.

The pretext objective has no source labels. The only cost query is an
exhaustive count for an endpoint-rooted path of length two. The input
adapter includes the frozen boundary detector from the prior study.
"""
from collections import Counter
from itertools import combinations,product
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json
import numpy as np

from .aggregate import CODES,optimize,template
from .bridge import encode
from .cactus_compiler import squares
from .compress import write
from .edits import CODES as TARGET,certify,count,parse
from .selector import prepare,messages,readout,OPERATIONS
from .selector_pools import task
from .train_edits import acquire,fit,SEEDS


def samples():
    data=[]
    for i in range(32):
        spec=template(2,[(0,1)],i)
        matrix=task(spec)
        _,graph=squares(matrix)
        proposals=[v for v,row in enumerate(graph) if len(row)==2 and any(len(graph[u])==3 for u in row)]
        rows=[[] for _ in range(matrix.m)]
        for v,u,*_ in matrix.edges:
            rows[v].append(u)
        item=dict(mask=i,rows=rows,taps=[x[2] for x in encode(matrix).edges],proposals=proposals)
        data.append((item,prepare(graph,proposals)))
    return data


def probe(data):
    # Evaluate unoptimized edge traversal on each graph. No answer key.
    table=[]
    scores=[]
    for record,(schedule,ports) in data:
        tallies=[]
        out=[]
        for code in product(range(2),range(6),range(4)):
            counts=Counter(readout(messages(schedule,code),ports))
            hist=[counts[i] for i in range(4)]
            tallies.append(hist)
            for choices in product(range(2),repeat=4):
                votes=[v for v,n in zip(choices,hist) for _ in range(n)]
                for operator in OPERATIONS:
                    value=votes[0]
                    for v in votes[1:]:
                        value=operator[v+value]
                    out.append(value)
        table.append(tallies)
        scores.append(out)
    return np.array(table),np.array(scores)


def hidden(code):
    return code[0]*24+code[1]*4+code[2]


def separate(scores,groups):
    pairs=[(i,j) for i,j in combinations(range(len(groups)),2) if groups[i]==groups[j]]
    totals=np.zeros(len(CODES),dtype=int)
    for i,j in pairs:
        totals+=scores[i]!=scores[j]
    active=totals==totals.max()
    return pairs,totals,active


def projected(mask):
    return sorted({(int(c[1]),int(c[2])) for c in CODES[mask]})


def run(out,clock=None):
    start,wall=process_time(),perf_counter()
    out.mkdir(parents=True,exist_ok=True)
    examples=samples()
    histogram,values=probe(examples)
    items=[d for d,_ in examples]
    groups=[d["mask"].bit_count() for d in items]
    write(out/"inputs.json",items)
    pairs,initial,eligible=separate(values,groups)
    results={}
    for seed in SEEDS:
        first=optimize(eligible[None,:],[1],[0],seed)
        field=hidden(first["versions"][-1]["code"])
        matched=[(n,tuple(t[field])) for n,t in zip(groups,histogram)]
        kept,conditional,mask=separate(values,matched)
        if not conditional.any():
            raise ValueError("no remaining contrasts")
        second=optimize(mask[None,:],[1],[0],seed)
        results[seed]=dict(first=first,second=second,eligible=kept,scores=conditional.tolist(),
                           positive=projected(conditional>0),best=projected(mask))
    write(out/"rounds.json",dict(scores=initial.tolist(),pairs=pairs,runs=results))
    elapsed=process_time()-start
    # The source representation is now frozen. Reveal a single scalar label.
    tree="((()))"
    predictions=np.array([[count(parse(tree),c) for c in TARGET]])
    fits={}
    for seed,item in results.items():
        source=item["second"]["versions"][-1]
        code=tuple(source["code"][1:3])
        trial=acquire([tree],"given",predictions,[0],code)
        trained=fit(trial,seed,source["logits"][1:3])
        selected=trained["versions"][-1]
        cert=certify(tuple(selected["code"]))
        fits[seed]=dict(charge=trained,trial=trial,certificate=cert)
        print(seed,"first",item["first"]["versions"][-1]["code"][1:3],
              "retained",len(item["eligible"]),"second",code,"count",trial["path"][0]["answer"],
              "certified",cert["exact"],"counterexample",cert["counterexample"],flush=True)
    write(out/"charges.json",fits)
    write(out/"selected.json",fits[SEEDS[0]]["charge"]["versions"][-1])
    print(len(pairs),"original pairs",int(initial.max()),"best dispersion",flush=True)
    if clock:
        write(clock,dict(source_cpu=elapsed,cpu=process_time()-start,elapsed=perf_counter()-wall))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/mini"))
    p.add_argument("--timings",type=Path)
    args=p.parse_args()
    run(args.out,args.timings)
