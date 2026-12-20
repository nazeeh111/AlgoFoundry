"""Recompute the registered decisions and cost reports from the archived panel."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import median,mean

module=runpy.run_path(str(Path(__file__).with_name("guard_panel.py")))
read,check=module["read"],module["check"]
seeds=module["SEEDS"]


def summary(data,name):
    items=[r["trials"][name] for r in data]
    base=[r["trials"]["plain"]["charged"] for r in data]
    row={v:sum(t[v] for t in items) for v in ("leaves","endpoints","charged","proposals","extra")}
    row["distances"]=sum(j["distances"] for t in items for j in t["layers"])
    row["hits"]=sum(j["hits"] for t in items for j in t["layers"])
    row["case_mean_saved"]=mean([1-v["charged"]/n for n,v in zip(base,items) if n])
    return row


def pair(data,method,baseline):
    sign=Counter()
    for row in data:
        a,b=[row["trials"][key]["charged"] for key in (method,baseline)]
        sign["win" if a<b else "loss" if a>b else "tie"]+=1
    return [sign[k] for k in ("win","tie","loss")]


def size(items):
    return dict(min=min(items),median=median(items),max=max(items))


def report(folder,times,src):
    tasks=dict(module["panel"]())
    timed=module["manifest"](folder,src,tasks)
    methods=sorted(read(folder/"inputs.json")["actors"]+["plain","convex","joint"])
    net=sorted({a.rsplit("-",1)[0] for a in methods if "-" in a})
    policies=sorted(set(methods)-set(module["CONTROLS"]))
    check(len(policies)==75,"missing fitted policies")
    time_data={}
    for key in sorted(timed):
        module["timing_check"](key,folder,times)
        time_data[key]=read(times/(key+".json"))["rows"]
    output={}
    for family in ("graph","stencil"):
        records={name:read(folder/(name+".json")) for name in tasks if name.startswith(family)}
        cases=list(records.values())
        total={arm:summary(cases,arm) for arm in methods}
        spreads={m:{c:size([total[f"{m}-{s}"][c] for s in seeds])
                    for c in ("charged","proposals","case_mean_saved")} for m in net}
        comparisons={}
        for other in net+list(module["CONTROLS"]):
            if other=="learn-1536":
                continue
            pairs={}
            for seed in seeds:
                final=f"learn-1536-{seed}"
                earlier=f"{other}-{seed}" if other in net else other
                pairs[seed]=dict(by_case=pair(cases,final,earlier),
                                 difference=total[final]["charged"]-total[earlier]["charged"])
            comparisons[other]=pairs
        orders={}
        for k in sorted({row["task"]["k"] for row in cases}):
            group=[row for row in cases if row["task"]["k"]==k]
            orders[k]={name:sum(r["trials"][name]["charged"] for r in group) for name in methods}
        timing={}
        for arm in module["TIMED"]:
            timing[arm]={metric:sum(median(s[metric] for s in batch if s["name"]==arm)
                                    for key,batch in time_data.items() if key.startswith(family))
                         for metric in ("cpu","elapsed")}
        best={key:row["best"] for key,row in records.items()}
        improves=[key for key,row in records.items() if row["best"] and row["best"][0]<
                  row["task"]["mass"]+(2*row["task"]["r"] if family=="graph" else 0)]
        def better(controls):
            return all(w["difference"]<0 for name in controls for w in comparisons[name].values())
        response=dict(cases=len(cases),accepted=sum(len(r["accepted"]) for r in cases),
                      improves=improves,best=best,totals=total,five_seeds=spreads,
                      paired=comparisons,orders=orders,timing=timing,
                      checkpoints=better(("learn-0","learn-512")),
                      staged=better(("learn-0","learn-512","repeat","last","flat","intact")),
                      faster=timing["learn-1536-101"]["cpu"]<timing["plain"]["cpu"])
        output[family]=response
        print(family,len(cases),"accepted",response["accepted"],"strict improvements",len(improves))
        for group in ("learn-0","learn-512","learn-1024","learn-1536","synthetic","structure",
                      "repeat","last","flat","intact","evolve","linear","broken"):
            print(group,spreads[group]["charged"],round(spreads[group]["case_mean_saved"]["median"],5))
        print("seed 101 vs init",comparisons["learn-0"][101])
        print("seed 101 vs early",comparisons["learn-512"][101])
        print("timed CPU ms",[(m,round(1000*v["cpu"],3)) for m,v in timing.items()])
        print("convex",total["convex"],"joint",total["joint"])
    return output


def expenses(root):
    result={}
    fit=[read(p) for p in sorted((root/"guard-cost").glob("*.json"))]
    compare=[read(p) for p in sorted((root/"guard-eval-cost").glob("*.json")) if p.name!="setup.json"]
    clocks=[read(p) for p in sorted((root/"guard-timing").glob("*.json")) if p.name!="setup.json"]
    check((len(fit),len(compare),len(clocks))==(51,99,11),"incomplete costs")
    for label,entries in (("fit",fit),("compare",[e for case in compare for e in case.values()]),
                          ("fresh",[e for case in clocks for e in case["rows"]])):
        result[label]={k:sum(row[k] for row in entries) for k in ("cpu","elapsed")}
    result["training_only"]={k:sum(row.get("training_"+k,0.) for row in fit)
                             for k in ("cpu","elapsed")}
    result["panel_setup"]=read(root/"guard-eval-cost"/"setup.json")
    result["timing_setup"]=read(root/"guard-timing"/"setup.json")
    return result


def run(root,out):
    summary=report(root/"guard-panel",root/"guard-timing",root/"guard-fit")
    summary["cost"]=expenses(root)
    for test in ("checkpoints","staged","faster"):
        summary[test]=all(summary[f][test] for f in ("graph","stencil"))
    print("cost",summary["cost"])
    raw=(json.dumps(summary,sort_keys=True,separators=(",",":"))+"\n").encode()
    if out.is_file():
        check(out.read_bytes()==raw,"archived result differs")
    else:
        out.write_bytes(raw)
    print("verified",sha256(raw).hexdigest())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,default=Path("results/guard-report.json"))
    run(**vars(p.parse_args()))
