"""Compile the complete library-to-program map using only the two source logs."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.positive import menu,schema
from algofoundry.readout import catalog,supports
from algofoundry.proof_map import compile_map
from algofoundry.train_correction import clock,duration,read,save
from .proof_change import cuts


def fired(x,borders):
    return [i for i,((mask,row,sign),b) in enumerate(zip(schema(),borders,strict=True))
            if sum(v*x[j] for j,v in row)<=b]


def records():
    borders={r["task"]:cuts(r["geometry"]) for r in read("results/measurement-model/batch.json")}
    return {(k,p):(x,fired(x,borders[k])) for k,p,x in read("results/read-store/observations.json")}


def run(out,timing):
    stamp=clock()
    store=records()
    order=sum(read("results/unpriced-sequence.json"),[])
    other=read("results/unpriced/balanced.json")["inputs"]
    fixed=[i for i,v in enumerate(menu()) if v in catalog()]
    masks=list(map(supports,menu()))
    samples={"history":order,"balanced":other}
    report={}
    work={"prepare":duration(stamp)}
    for name,rows in samples.items():
        tick=clock()
        values,observed=zip(*(store[tuple(r)] for r in rows))
        info=compile_map(values,observed,masks,fixed)
        work[name]=duration(tick)
        print(name,len(info["solves"]),info["root"],work[name],flush=True)
        report[name]=info
    save(out,dict(rules=menu(),samples=report))
    save(timing,work)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
