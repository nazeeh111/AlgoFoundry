"""Derive auxiliary paper quantities from the sealed records, without fitting."""
from pathlib import Path
from statistics import mean,median
from collections import defaultdict
import json
import gzip

from algofoundry.evaluation import read,SEEDS

LOCK=Path("results/locked")


def load(path):
    return json.loads(Path(path).read_bytes())


def train():
    roll=[]
    for seed in SEEDS:
        meta=load(f"checkpoints/research/{seed}/run.json")
        fields=("completions","states","tasks","cpu_us","predictions","decisions","pairs")
        totals={k:sum(phase[k] for phase in meta["collection"]) for k in fields}
        totals.update({k:meta[k] for k in ("elapsed_s","parent_cpu_s")})
        totals["updates"]=sum(meta["fit"][k]["steps"] for k in ("dense","sparse","echo"))
        totals["all_updates"]=sum(r["steps"] for part in meta["fit"].values()
                                  for r in (part if isinstance(part,list) else [part]))
        totals["cost_labels"]=0
        totals["informative"]=0
        for phase in range(3):
            with gzip.open(f"checkpoints/research/{seed}/phase{phase}.jsonl.gz") as f:
                for line in f:
                    costs=json.loads(line)["costs"]
                    totals["cost_labels"]+=len(costs)
                    totals["informative"]+=int(len(set(costs))>1)
        roll.append(totals)
    return dict(release=roll[0],all={k:sum(r[k] for r in roll) for k in roll[0]})


def summarize():
    a=load(LOCK/"summary.json")
    b=load("results/bench/summary.json")["data"]
    grid=a["primary"]
    gaps=load("results/forest/audit.json")["grid_gaps"]
    forest={k:dict(additional=mean(sum(v) for n,v in gaps.items() if n.endswith(k)),
                   exact=mean(v.count(0) for n,v in gaps.items() if n.endswith(k)))
            for k in ["feedback","shuffled"]}
    other={}
    general=a["general"]
    for f,raw in general.items():
        m=raw["methods"]
        costs={}
        for key in ("start","dense","sparse","echo","repeat","shuffled"):
            costs[key]=mean(m[f"{seed}-{key}"]["total"] for seed in SEEDS)
        costs.update({k:q["total"] for k,q in m.items() if not k[0].isdigit()})
        other[f]=dict(direct=raw["direct"],means=costs)
    methods=a["search"]["pores"]
    search={}
    for agent in methods:
        v=[a["search"][f][agent] for f in ("bonds","pores")]
        data={k:sum(q[k] for q in v) for k in ("one","three","hits","states","search_us","completions")}
        if "cpu" in v[0]:
            data["cpu"]=sum(q["cpu"] for q in v)
        data["hit_avg"]=sum(q["hits"]*q["conditional_hit_steps"] for q in v)/data["hits"]
        data["general"]={f:a["search"][f][agent]["three"] for f in general}
        search[agent]=data
    coastal=read(LOCK/"coast.jsonl.gz")
    performance={}
    for op in b["world"]:
        performance[op]={}
        for key in b["world"][op]:
            x=[v[op][key]["cpu_speedup"] for v in b.values()]
            performance[op][key]=dict(low=min(x),high=max(x),median=median(x),
                world=next(v[op][key] for k,v in b.items() if k=="world"))
    timings={r["name"]:dict(choice_us=r["choice_cpu_us"]["101-echo"],exact_checked_us=r["exact_with_check_us"])
             for r in coastal}
    diagnostics=read(LOCK/"types.jsonl.gz")
    kinds={k:dict(distinct=sum(bool(x[k]) for x in diagnostics),count=sum(x[k] for x in diagnostics),
                  unobserved=sum(x[k] for x in diagnostics if not x["active"]),
                  unlabelled=sum(x[k] for x in diagnostics if not x["supervised"]))
           for k in ("active","supervised","offered","chosen")}
    return dict(training=train(),primary=grid,forest=forest,search=search,
                other=other,benchmarks=performance,discovery=timings,types=kinds)


if __name__=="__main__":
    out=summarize()
    raw=json.dumps(out,sort_keys=True,indent=2)+"\n"
    dest=Path("results/paper.json")
    if dest.exists() and dest.read_text()!=raw:
        raise ValueError("paper data differ")
    if not dest.exists():
        dest.write_text(raw)
    for k in ["training","forest","other","search","types"]:
        print(k,out[k])
    print("world",out["discovery"]["world"])
    for k,v in out["benchmarks"].items():
        print(k, [(s,round(m["median"],4)) for s,m in v.items()])
        print("world",v["echo"]["world"])
