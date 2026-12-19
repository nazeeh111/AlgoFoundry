"""Prespecified paired summaries. Targets, seeds and estimands are fixed in protocol.md."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import numpy as np

from .evaluation import ACTORS,SEEDS,read
from .splits import GRID_FAMILIES, GENERAL
from .replay import TIMED

CONTRASTS=("start","dense","shuffled","repeat","frequency","min_degree")
HAND=("frequency","min_degree","neighbor")


def average(values):
    return float(np.mean(list(values)))


def write(path, obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n")


def summarize_grids(rows):
    methods={}
    regret={}
    potential=np.array([r["direct"]-r["optimum"] for r in rows])
    optimum=np.array([r["optimum"] for r in rows])
    for label in (*ACTORS,*HAND):
        tags=[f"{seed}-{label}" for seed in SEEDS] if label in ACTORS else [label]*len(SEEDS)
        saved=np.array([[len(r["selections"][tag]) for tag in tags] for r in rows])
        gap=potential[:,None]-saved
        regret[label]=gap/np.maximum(potential[:,None],1)
        if np.any(gap<0) or np.any(saved<0):
            raise ValueError("invalid cost")
        methods[label]=dict(regret=float(regret[label].mean()),
            exact_rate=float((gap==0).mean()), mean_gap=float(gap.mean()),
            cost=average((gap+optimum[:,None]).sum(axis=0)),
            per_seed_regret=list(map(float,regret[label].mean(axis=0))),
            release_total=int((gap[:,0]+optimum).sum()),release_exact=int((gap[:,0]==0).sum()),
            release_gap=int(gap[:,0].sum()))
    overall=dict(n=len(rows),direct=int((optimum+potential).sum()),
                 optimum=int(optimum.sum()),max_savings=int(potential.sum()),methods=methods)
    return overall,regret


def contrasts(rows,regret):
    # Resampling unit is a mask, paired across all methods and seeds. Source
    # parity and population counts are conditioned on by stratification.
    if len(rows)!=128:
        raise ValueError("expected exactly two panels of 64")
    d=np.stack([regret[m]-regret["echo"] for m in CONTRASTS],axis=2)
    rng=np.random.default_rng(52061)
    means=d.mean(axis=1)
    samples=np.zeros((20000,len(CONTRASTS)))
    for f in GRID_FAMILIES:
        for source in (0,1):
            ids=[i for i,r in enumerate(rows) if r["name"].startswith(f+"-") and r["source"]==source]
            if len(ids)!=32:
                raise ValueError("unbalanced source color")
            draws=rng.choice(ids,size=(20000,len(ids)))
            samples+=means[draws].sum(axis=1)/len(rows)
    eps=math.sqrt(2*math.log(2*len(CONTRASTS)/.05)/len(rows))
    result={}
    for i,label in enumerate(CONTRASTS):
        v=means[:,i]
        point=average(v)
        tail=.025/len(CONTRASTS)
        q=np.quantile(samples[:,i],[tail,.025,.975,1-tail])
        result[label]=dict(effect=point,interval95=[float(q[1]),float(q[2])],
            nominal_adjusted=[float(q[0]),float(q[-1])],
            hoeffding=[max(-1.,point-eps),min(1.,point+eps)],
            wins=int((v>1e-12).sum()),ties=int((abs(v)<=1e-12).sum()),
            losses=int((v< -1e-12).sum()),per_seed=list(map(float,d[:,:,i].mean(axis=0))))
    return result


def matched_agent(rows, oracle):
    result={}
    for name in rows[0]["solutions"]:
        ps=[r["solutions"][name] for r in rows]
        costs=[r["cutoffs"][name] for r in rows]
        result[name]={k:sum(c[k] for c in costs) for k in ("one","three","cpu")}
        result[name].update(search_us=sum(p["search_us"] for p in ps),
                            completions=sum(p["completions"] for p in ps),
                            states=sum(p["states"] for p in ps),
                            cpu_cap_us=sum(c["limit_us"] for c in costs) if name in TIMED else None)
        if name not in TIMED:
            result[name].pop("cpu")
        if oracle:
            hits=[next((step for step,cost in p["curve"] if cost==oracle[p["task"]]),None) for p in ps]
            result[name].update(hits=sum(h is not None for h in hits),
                misses=sum(h is None for h in hits),
                conditional_hit_steps=average(h for h in hits if h is not None) if any(hits) else None)
    return result


def summarize(root):
    out={}
    populations=[]
    for family in (*GRID_FAMILIES,"shift"):
        p=read(root/(family+".jsonl.gz"))
        out[family],_=summarize_grids(p)
        if family in GRID_FAMILIES:
            populations.extend(p)
    out["primary"],regret=summarize_grids(populations)
    out["contrasts"]=contrasts(populations,regret)
    out["relabel"]={}
    for m in populations[0]["relabelled_savings"]:
        actual=[len(r["selections"][m]) for r in populations]
        replicates=[r["relabelled_savings"][m] for r in populations]
        out["relabel"][m]=dict(original=sum(actual),replicates=np.sum(replicates,axis=0).tolist(),
             changed=sum(len(set([a]+rr))>1 for a,rr in zip(actual,replicates)))
    out["coast"]={r["name"]:dict(direct=r["direct"],optimum=r["optimum"],faces=r["faces"],
                    matches=len(r["certificate"]["matching"]),
                    costs={k:r["direct"]-len(sel) for k,sel in r["selections"].items()})
                  for r in read(root/"coast.jsonl.gz")}
    out["native"]={}
    for family in GRID_FAMILIES:
        records=read(root/(family+"-native.jsonl.gz"))
        out["native"][family]={k:dict(total=sum(len(r["solutions"][k]["ops"]) for r in records),
                cpu_us=sum(r["solutions"][k]["cpu_us"] for r in records))
                for k in records[0]["solutions"]}
    out["general"]={}
    for f in GENERAL:
        records=read(root/(f+".jsonl.gz"))
        sums={}
        for label in records[0]["solutions"]:
            ss=[r["solutions"][label] for r in records]
            sums[label]=dict(total=sum(len(p["ops"]) for p in ss),
                per_direct=average(len(p["ops"])/r["direct"] for p,r in zip(ss,records)),
                cpu_us=sum(p["cpu_us"] for p in ss),states=sum(p["states"] for p in ss),
                completions=sum(p["completions"] for p in ss))
        out["general"][f]=dict(direct=sum(r["direct"] for r in records),n=len(records),methods=sums)
    out["search"]={}
    oracle={r["name"]:r["optimum"] for r in populations}
    for family in GRID_FAMILIES+GENERAL:
        records=read(root/(family+"-search.jsonl.gz"))
        out["search"][family]=matched_agent(records,oracle if family in GRID_FAMILIES else {})
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",nargs="?",type=Path,default=Path("build/final"))
    root=parser.parse_args().root
    report=summarize(root)
    write(root/"summary.json",report)
    print(json.dumps(report["contrasts"],indent=2))
