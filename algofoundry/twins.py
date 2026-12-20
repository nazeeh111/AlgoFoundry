"""Post hoc, connected and vote-matched teaching pair. See docs/twins-plan.md."""
from collections import Counter
from pathlib import Path
from time import process_time
import argparse
import json
import numpy as np

from .bridge import encode
from .boundary import compile_program
from .compress import write
from .cactus_compiler import squares
from .selector import prepare
from .selector_eval import policies, trial
from .selector_pools import task
from .train_selector import SEEDS, all_queries, SPACE, fit
from .grow_test import read


def examples():
    pair=[]
    for lengths in [[6,6,5,5,5],[6,5,5,6,5]]:
        links=[[0,1,5],[1,2,5]]
        for i,(u,value) in enumerate(zip([0,0,1,2,2],lengths),3):
            links.append([u,i,value])
        pair.append(dict(n=3,links=links,cycles=[19]*5))
    return pair


def collect(out):
    ids = np.asarray(read(Path("results/growth"))["source"]["initial_ids"],dtype=np.int64)
    certs = json.loads(Path("results/grow_test/certificates.json").read_bytes())
    programs = policies(Path("results/selector"))
    query = trial(examples(),programs,ids,certs,Counter())
    truth,labels = [],[]
    for i,item in enumerate(query["instances"]):
        t = task(item["spec"])
        _,graph = squares(t)
        prep = prepare(graph,item["proposals"])
        truth.append(all_queries(prep))
        blocked=[u for u in item["proposals"] if item["forced"][u]<item["best"]]
        labels.append(int(bool(blocked)))
        scalar = encode(t)
        compiled,_ = compile_program(scalar,audit=True)
        item["rows"] = [[] for _ in range(t.m)]
        for v,w,*_ in t.edges:
            item["rows"][v].append(w)
        item["taps"] = [x for a,b,x,y,z in scalar.edges]
        item["program"] = compiled
        print(i, item["actions"],len(item["proposals"]),item["best"],len(blocked),
              len(item["taps"]),len(compiled["ops"]),item["remaining"],flush=True)
    out.mkdir(parents=True,exist_ok=True)
    write(out/"examples.json",query)
    scores = np.stack(truth)
    passing = scores==np.asarray(labels)[:,None]
    perfect = SPACE[passing.all(axis=0)].tolist()
    print("survivors",passing.sum(axis=1),perfect,flush=True)
    write(out/"programs.json",dict(labels=labels,scores=scores.tolist(),perfect=perfect))
    cases = [("negative",[0]),("positive",[1]),("joint",[0,1]),("reverse",[1,0]),("flip",[0,1])]
    for tag,order in cases:
        y = labels[::-1] if tag=="flip" else labels
        runs = [fit(scores,y,order,seed) for seed in SEEDS]
        write(out/(tag+".json"),runs)
        print(tag,sum(r["versions"][-1]["code"] in perfect for r in runs),
              [r["versions"][-1]["code"] for r in runs],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=Path("build/twins"))
    start = process_time()
    collect(parser.parse_args().out)
    print("CPU",process_time()-start)
