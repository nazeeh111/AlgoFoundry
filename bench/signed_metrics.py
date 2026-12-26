"""Score only a closed, independently checked signed-instrument panel."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from algofoundry.train_correction import read,save
from algofoundry.two_attempts import require
from .read_transfer import exact_tail
from .signed_study import MAIN,LEGACY,prior

FROZEN="qwen"
FAMILIES=("wave","fringe")


def counts(row):
    a=row["trials"]
    h1=int(a[0]["success"])
    h2=int(a[-1]["success"])
    require(len(a)==2-h1 and h1<=h2,"stopping rule")
    return Counter(first=h1,both=h2,loss=2-h1-h2,queries=len(a),
                   unique=row["distinct"],prefixes=row["prefixes"])


def paired(delta):
    blocks=Counter()
    for key,value in delta.items():
        blocks[key.rsplit("-",1)[0]]+=value
    p=exact_tail(blocks.values())
    total=sum(delta.values())
    return dict(savings=total,win=sum(t>0 for t in delta.values()),
                loss=sum(t<0 for t in delta.values()),ties=sum(t==0 for t in delta.values()),
                positive=sum(t>0 for t in blocks.values()),negative=sum(t<0 for t in blocks.values()),
                blocks=len(blocks),p=str(p),passes=total>0 and p<F(1,20))


def score(data):
    groups={}
    for tag in ("total","wave","fringe","wave-shift","fringe-shift"):
        prefix,_,shift=tag.partition("-")
        group={key:d for key,d in data.items() if tag=="total" or
               (key.startswith(prefix+"-") and (not shift or key.endswith("-shift")))}
        names=list(next(iter(group.values())))
        arms={}
        comparisons={}
        for name in names:
            billing=Counter()
            for row in group.values():
                billing.update(row[name])
            arms[name]=billing
            if name!=MAIN:
                comparisons[name]=paired({k:r[name]["loss"]-r[MAIN]["loss"] for k,r in group.items()})
        groups[tag]=dict(tasks=len(group),agents=arms,comparisons=comparisons)
    def better(names,shift=False):
        return all(groups[d+("-shift" if shift else "")]["comparisons"][n]["passes"]
                   for d in FAMILIES for n in names)
    controls=["frontier-initial","beam-09","beam-14"]
    early=[f"after-{j}" for j in range(1,7)]
    methods=groups["total"]["comparisons"]
    base=better(controls)
    fixed=better([f"beam-{i:02}" for i in range(18)])
    agent=better([*LEGACY,FROZEN])
    decisions=dict(transfer=base,cumulative=base and better(early),
                   shifted=better(controls,True),search=fixed and agent,
                   combined=better(methods))
    return dict(groups=groups,criteria=decisions)


def run(root,timing,out,clocks):
    meta=read(root/"run.json")
    check=read(root/"audit.json")
    agents=read(root/"models.json")["agents"]
    require(check["seed"]==meta["seed"] and check["cases"]==len(meta["keys"]) and
            check["actors"]==len(agents)+1,"open panel")
    data={}
    usage={k:Counter() for k in [*agents,"precision","setup","verify","real","frozen","frozen_setup"]}
    def get(kind,key):
        name=f"{kind}/{key}.json"
        d=prior(root/name,timing/name)
        require(d is not None,"missing record")
        return d,read(timing/name)
    keys=meta["keys"]
    for j in range(0,len(keys),12):
        block,t=get("language",f"{j//12:03}")
        usage["frozen"].update(t["time"])
        usage["frozen_setup"].update(t["setup"])
        for key in keys[j:j+12]:
            result,c=get("local",key)
            row=dict(result["runs"],qwen=block[key])
            data[key]={name:counts(item) for name,item in row.items()}
            usage["setup"].update(c["setup"])
            for k,d in c["agents"].items():
                usage[k].update(d)
            _,times=get("reference",key)
            usage["real"].update(times["prepare"])
            usage["precision"].update(times["search"])
            usage["verify"].update(times["verify"])
    report=score(data)
    require(sum(r["queries"] for r in report["groups"]["total"]["agents"].values())==
            check["counts"]["proposals"],"billing")
    loads={}
    for pattern in ("load-*","finish-*","models"):
        for p in timing.glob(pattern+".json"):
            loads[p.name]=read(p)
    save(clocks,dict(cost=usage,initialization=loads))
    save(out,report)
    print(report["criteria"],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("root","timing","out","clocks"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
