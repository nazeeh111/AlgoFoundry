"""Frozen comparisons and all-run costs for compact synthesis."""
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median
import argparse
import runpy

api=runpy.run_path(str(Path(__file__).with_name("period_panel.py")))
read,write,check=api["read"],api["write"],api["check"]
SEEDS=api["SEEDS"]
FIXED=api["FIXED"]
GROUPS=("learn-0","learn-128","learn-256","learn-384","repeat","last","flat","broken",
        "static","inverse")


def rank(scores):
    return -scores["success"],scores["proposals"]


def compare(rows,left,right):
    return rank(rows[left])<rank(rows[right])


def family(root,tag,ranks):
    panel=root/"period-panel"
    tools=root/"period-eval-cost"
    table=defaultdict(Counter)
    cases={}
    exact=Counter()
    groups=defaultdict(list)
    for p in api["PERIODS"]:
        name=f"{tag}-{p}"
        entry=read(panel/(name+".json"))
        costs=read(tools/(name+".json"))
        expected=ranks.get(name)
        by_case={}
        total=Counter()
        for method,items in entry["methods"].items():
            t=items["trials"]
            value=dict(success=sum(x["success"] for x in t),
                       iterations=sum(x["iterations"] for x in t),
                       proposals=sum(x["iterations"] for x in t)*(p-1)**2,
                       eligible=sum(y[2] for x in t for y in x["path"][:-1]),
                       **costs["prices"][method])
            table[method].update(value)
            total.update(value)
            by_case[method]=value
            groups[method].extend([x["success"] for x in t])
        if expected is not None:
            check(all(total[k]==v for k,v in expected.items()),"rank audit totals")
        exact.update({v:costs[v] for v in ("setup","cpu","elapsed")})
        exact.update(trajectories=sum(len(x["trials"]) for x in entry["methods"].values()),
                     proposals=total["proposals"],success=total["success"])
        cases[p]=by_case
    ordered=sorted(table,key=lambda name:(rank(table[name]),name))
    summary={}
    for label in GROUPS:
        by_seed=[table[f"{label}-{s}"] for s in SEEDS]
        summary[label]={}
        for statistic in ("success","proposals","eligible","kernel","validation","compile","elapsed"):
            values=[item[statistic] for item in by_seed]
            summary[label][statistic]=[min(values),median(values),max(values)]
    checks={}
    for label in GROUPS:
        if label=="learn-384":
            continue
        out=[]
        for seed in SEEDS:
            left,right=(f"{item}-{seed}" for item in ("learn-384",label))
            w,l=sum(a and not b for a,b in zip(groups[left],groups[right])),sum(
                    b and not a for a,b in zip(groups[left],groups[right]))
            out.append(dict(better=compare(table,left,right),wins=w,losses=l,
                            ties=len(groups[left])-w-l))
        checks[label]=out
    return dict(all_methods=table,totals=exact,by_seed=summary,paired=checks,per_period=cases,
                best=ordered[0],best_fixed=next(name for name in ordered if name in FIXED))


def training(root):
    src=root/"period-fit"
    cost=root/"period-cost"
    counts=defaultdict(Counter)
    for f in sorted(src.glob("*-*.json")):
        kind=f.name.split("-")[0]
        report=read(f)
        price=read(cost/f.name)
        entry=counts[kind]
        entry.update(price)
        if kind=="inverse":
            entry.update(steps=len(report["history"]),examples=len(report["history"])*64,
                         alternatives=len(report["history"])*64*24)
        else:
            for row in report["history"]:
                p=row["p"]
                entry.update(steps=1,starts=len(row["reward"]),success=row["success"],
                             iterations=row["work"],proposals=row["work"]*(p-1)**2,
                             budget=12*(2*p)*(p-1)**2)
    return dict(setup=read(cost/"setup.json"),policies=counts)


def assess(root):
    ranks=read(root/"period-ranks.json") if (root/"period-ranks.json").is_file() else {}
    data={tag:family(root,tag,ranks) for tag in ("affine","permuted")}
    for name,record in data.items():
        print(name,record["totals"])
        for method in GROUPS:
            print(method,record["by_seed"][method]["success"],
                  record["by_seed"][method]["proposals"])
        print("leaders",record["best"],record["best_fixed"])
    def passed(controls):
        return all(x["better"] for name in ("affine","permuted") for label in controls
                   for x in data[name]["paired"][label])
    checkpoints=("learn-0","learn-128")
    data["robust"]=passed(checkpoints)
    data["staged"]=passed(checkpoints+("repeat","last","flat"))
    data["adaptive"]=passed(checkpoints+("static",))
    data["training"]=training(root)
    print({k:data[k] for k in ("robust","staged","adaptive")})
    return data


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,default=Path("results/period-report.json"))
    args=p.parse_args()
    write(args.out,assess(args.root))
