"""Apply the predeclared comparisons after independent decision replay."""
from collections import Counter
from math import isfinite
from pathlib import Path
from statistics import median
import argparse
import runpy

HERE=Path(__file__).parent
panel_reader=runpy.run_path(str(HERE/"marginal_panel.py"))
SEEDS,FIXED,LEGACY,AGENTS=(panel_reader[k] for k in ("SEEDS","FIXED","LEGACY","AGENTS"))
digest,read,save,check=(panel_reader[k] for k in ("digest","read","save","check"))
PICK="learn-288-101"
FAMILIES=("cycle","surface")
COMPARATORS=tuple(FIXED)+tuple(LEGACY)+("memory","phase-pilot","ridge-0.01",
                                      "ridge-0.1","ridge-1.0","ridge-10.0")


def paired(a,b):
    both=sum(x and y for x,y in zip(a,b,strict=True))
    return dict(left=sum(a),right=sum(b),wins=sum(a)-both,losses=sum(b)-both,
                delta=sum(a)-sum(b),both=both,neither=len(a)-sum(a)-sum(b)+both)


def tests(actions):
    scores={k:sum(s) for k,s in actions.items()}
    outcomes={}
    passes=Counter()
    for seed in SEEDS:
        curve=[f"learn-{m}-{seed}" for m in (0,96,192,288)]
        fit=curve[-1]
        terms={
            "transfer":[(fit,r) for r in curve[:2]],
            "feedback":[(fit,f"broken-{seed}")],
            "accumulation":[(fit,f"{k}-{seed}") for k in ("repeat","last","reverse","flat")],
            "monotone":list(zip(curve[1:],curve[:-1])),
            "superior":[(fit,r) for r in (*COMPARATORS,f"evolve-{seed}")],
            "features":[(fit,f"{k}-{seed}") for k in ("no_phase","no_next")]}
        record={}
        for name,cases in terms.items():
            record[name]=[dict(a=a,b=b,**paired(actions[a],actions[b])) for a,b in cases]
            passes[name]+=int(all(x["delta"]>0 for x in record[name]))
        outcomes[str(seed)]=record
    fixed=max(scores[k] for k in FIXED)
    return dict(scores=scores,paired={k:paired(actions[PICK],v) for k,v in actions.items()},
                by_seed=outcomes,isolated_wins=dict(passes),
                best_fixed=[k for k in FIXED if scores[k]==fixed],
                curve=[[scores[f"learn-{j}-{k}"] for k in SEEDS] for j in (0,96,192,288)])


def costs(items):
    check(all(len(x)==2 and all(t>=0 and isfinite(t) for t in x) for x in items),"resource record")
    if not items:
        return dict(cpu=0,wall=0,median_cpu=None,median_wall=None)
    return dict(cpu=sum(x for x,y in items),wall=sum(y for x,y in items),
                median_cpu=median(x for x,y in items),median_wall=median(y for x,y in items))


def summarize(cases,policies,rows,prices,independent):
    live=[k for k in cases if rows[k]["reference"]["status"]=="success"]
    result=dict(n=len(cases),resolved=len(live),unresolved=[k for k in cases if k not in live])
    actions={p:[rows[k]["actors"].get(p,{}).get("success",False) for k in cases] for p in policies}
    result.update(tests(actions))
    strata={}
    for i,k in enumerate(cases):
        spec=rows[k]["spec"]
        tags=[k.split("-")[-1],"k="+str(spec["degree"]),"s="+str(spec["size"])]
        if k in live:
            mem=rows[k]["actors"]["memory"]
            tags+=["match" if mem["matches"] else "novel-contrast",
                   "reachable" if independent[k]["reachable"] else "unreachable",
                   "zero" if rows[k]["reference"]["proof"]["bits"]==0 else "positive"]
        for tag in tags:
            strata.setdefault(tag,[]).append(i)
    result["strata"]={g:dict(n=len(ids),scores={m:sum(v[i] for i in ids)
                      for m,v in actions.items()}) for g,ids in strata.items()}
    ref=Counter()
    for k in cases:
        ref.update(rows[k]["reference"]["work"])
        ref["initial_pivots"]+=rows[k]["initial_pivots"]
    result["reference"]=dict(ref)
    result["depths"]=dict(Counter(str(rows[k]["reference"]["proof"]["bits"]) for k in live))
    counts=Counter()
    for k in cases:
        counts.update(independent[k])
    result["checked"]=dict(counts)
    result["clocks"]={u:costs([prices[k][u] for k in relevant]) for u,relevant in
                       (("geometry",cases),("threshold",cases),("verification",live),
                        ("sensitivities",live))}
    result["actor_clocks"]={m:costs([prices[k]["actors"][m] for k in live]) for m in policies}
    search={}
    for j in (1,2,4,8):
        hits={m:[any(q["success"] for q in rows[k]["agents"][m]["history"][:j])
                 if k in live else False for k in cases] for m in AGENTS}
        search[str(j)]=dict(hits={m:sum(v) for m,v in hits.items()},
            paired={m:paired(hits["final"],v) for m,v in hits.items()})
    result["search"]=search
    result["search_win"]=len(live)==len(cases) and all(
        row["delta"]>0 for k,row in search["8"]["paired"].items() if k!="final")
    result["agents"]={}
    for m in AGENTS:
        tally=Counter()
        for k in live:
            tally.update(rows[k]["agents"][m]["work"])
        result["agents"][m]=dict(work=dict(tally),clocks=costs([prices[k]["agents"][m] for k in live]))
    return result


def training(root):
    count=Counter()
    groups={}
    loc={}
    for p in sorted((root/"marginal-source").glob("*-*.json")):
        d=read(p)
        src=d["spec"]["family"]
        slots=groups.setdefault(src,Counter())
        size=len(d["costs"])
        slots.update(grids=1,leaves=size,decision_points=size-1,reachable=int(d["valid"]>0),
                     viable=d["valid"],readings=(size-1)*2*(1+d["spec"]["k"]+d["spec"]["size"]))
        loc[d["key"]]=(size-1,(size-1)*2*(1+d["spec"]["k"]+d["spec"]["size"]))
    for c in groups.values():
        count.update(c)
    check(count["grids"]==462 and len(loc)==462,"training inventory")
    fits={}
    for p in sorted((root/"marginal-fit").glob("*-*.json")):
        d=read(p)
        groups_={(r["stage"],r["tile"]):r["cases"] for r in d["batches"]}
        ordered=[k for ids in groups_.values() for k in ids]
        check(len(ordered)==len(loc) and set(ordered)==set(loc),"incorrect partition")
        cases=Counter()
        for i,j,loss,sites,nodes in d["history"]:
            names=groups_[i,j]
            multiplier=8 if d["mode"]=="evolve" else 1
            check(len(names)==6 and sites==multiplier*sum(loc[n][1] for n in names) and
                  nodes==multiplier*sum(loc[n][0] for n in names),"unmatched batch costs")
            cases.update(names*multiplier)
        check(sum(cases.values())==288*6,"batch count")
        fits[p.stem]=dict(updates=len(d["history"]),unique=len(cases),
                          sites=d["sites"],branches=d["branches"])
    check(len(fits)==60,"fit count")
    ledgers={}
    for folder in ("marginal-source-cost","marginal-fit-cost","adjacent-pilots/source-cost"):
        entries=[read(p) for p in sorted((root/folder).glob("*.json")) if p.name!="inputs.json"]
        ledgers[folder]=costs([(r["cpu"],r["wall"]) for r in entries])
    for path in ("marginal-control-cost","adjacent-pilots/sensor-cost","adjacent-pilots/phase-cost"):
        d=read(root/(path+".json"))
        if "cpu" in d:
            data=[d]
        elif "timing" in d:
            data=[d["setup"],*d["timing"].values()]
        else:
            data=list(d.values())
        ledgers[path]=costs([(r["cpu"],r["wall"]) for r in data])
    return dict(counts=dict(count),families={k:dict(c) for k,c in groups.items()},
                exposure=fits,ledger=ledgers)


def run(root,panel,prices,audit,seed,out,fixture):
    meta=read(panel/"inputs.json")
    replay=read(audit)
    check(meta==read(prices/"inputs.json") and meta["seed"]==seed==replay["seed"] and
          meta["fixture"] is fixture and len(meta["cases"])==(36 if fixture else 180) and
          meta["cases"]==list(dict(panel_reader["expected"](seed,fixture))),"identity")
    data={}
    clocks={}
    totals=Counter()
    for key in meta["cases"]:
        path=panel/(key+".json")
        d=read(path)
        t=read(prices/path.name)
        stats=replay["records"][key]
        check(key==d["key"] and t["sha256"]==digest(path) and set(t["actors"])==set(d["actors"])
              and set(t["agents"])==set(d["agents"]),"clock identity")
        check(stats.get("valid",0)==sum(r["success"] for r in d["actors"].values()) and
              stats.get("attempts",0)==sum(len(r["history"]) for r in d["agents"].values()),
              "verified totals")
        totals.update(stats)
        data[key],clocks[key]=d,t
    check(dict(totals)==replay["totals"],"audit mismatch")
    families={k:summarize([a for a in data if a.startswith(k+"-")],meta["policies"],
              data,clocks,replay["records"]) for k in FAMILIES}
    outcomes={name:all(z["n"]==z["resolved"] and z["isolated_wins"][name]==5
              for z in families.values()) for name in families["surface"]["isolated_wins"]}
    outcomes["feedback"]&=outcomes["transfer"]
    outcomes["accumulation"]&=outcomes["feedback"]
    outcomes["agent"]=all(v["search_win"] for v in families.values())
    training_data=training(root)
    components=dict(training=sum(q["cpu"] for q in training_data["ledger"].values()),
                    loading=read(prices/"setup.json")["cpu"])
    for group in families.values():
        for k,q in group["clocks"].items():
            components[k]=components.get(k,0.)+q["cpu"]
        components["single"]=components.get("single",0.)+sum(q["cpu"] for q in group["actor_clocks"].values())
        components["search"]=components.get("search",0.)+sum(q["clocks"]["cpu"] for q in group["agents"].values())
    obj=dict(seed=seed,fixture=fixture,panels=families,tests=outcomes,measured_cpu=components,
             total_cpu=sum(components.values()),training=training_data,checked=replay["totals"])
    save(out,obj)
    print("fixture",fixture,"criteria",outcomes)
    for k,x in families.items():
        print(k,x["resolved"],x["curve"],x["best_fixed"],x["search"]["8"]["hits"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--panel",type=Path,required=True)
    p.add_argument("--prices",type=Path,required=True)
    p.add_argument("--audit",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--fixture",action="store_true")
    run(**vars(p.parse_args()))
