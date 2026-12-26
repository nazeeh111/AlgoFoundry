"""Independent performance counts and signed-operator transfer test.

Audit every terminal candidate against an exact rational calculation.
Use the independent weighted suffix solver from the historical range
audit. Compare its extrema with the prefix-DAG implementation.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
import runpy

HERE=Path(__file__).parent
controller=runpy.run_path(str(HERE/"signed_study.py"))
lib=runpy.run_path(str(HERE/"library.py"))
ranges=runpy.run_path(str(HERE/"memory_range.py"))
reader=lib["prior"]
check,read,raw,ALL=(lib[k] for k in ("check","read","raw","ALL"))
families=("wave","fringe")


def compare(values):
    delta=Counter()
    for k,u in values.items():
        instrument="-".join(k.split("-")[:-1])
        delta[instrument]+=u
    pos=sum(v>0 for v in delta.values())
    neg=sum(v<0 for v in delta.values())
    wins=sum(t>0 for t in values.values())
    losses=sum(t<0 for t in values.values())
    total=sum(delta.values())
    tail=reader["tail"](delta.values())
    return dict(savings=total,win=wins,ties=len(values)-wins-losses,loss=losses,
                blocks=len(delta),positive=pos,negative=neg,p=str(tail),passes=total>0 and 20*tail<1)


def study(root):
    data={}
    manifest=read(root/"run.json")
    freeze=read(root/"audit.json")
    keys=list(controller["s"]["keys"](manifest["fixtures"]))
    names=read(root/"models.json")["agents"]+["qwen"]
    check(len(keys)==freeze["cases"] and len(names)==freeze["actors"] and manifest["keys"]==keys,
          "missing replay")
    for j,k in enumerate(keys):
        if j%12==0:
            batch=read(root/"language"/("%03d.json"%(j//12)))
        logs=read(root/"local"/(k+".json"))["runs"]
        logs["qwen"]=batch[k]
        data[k]=logs
    views={}
    for label in ("total","wave","fringe","wave-shift","fringe-shift"):
        included=[k for k in keys if label=="total" or
            (k.split("-")[0]==label.split("-")[0] and ("-" not in label or k.endswith("-shift")))]
        stats={}
        diffs={}
        def misses(log):
            return sum(int(not r["success"]) for r in log["trials"])
        for name in names:
            rows=[data[k][name] for k in included]
            summary=dict(first=sum(int(v["trials"][0]["success"]) for v in rows),
                both=sum(int(v["trials"][-1]["success"]) for v in rows),loss=sum(map(misses,rows)),
                queries=sum(len(v["trials"]) for v in rows),unique=sum(v["distinct"] for v in rows),
                prefixes=sum(v["prefixes"] for v in rows))
            check(2*len(rows)-summary["first"]-summary["both"]==summary["loss"],"failure count")
            stats[name]=summary
            if name!="frontier":
                diffs[name]=compare({k:misses(data[k][name])-misses(data[k]["frontier"]) for k in included})
        views[label]=dict(tasks=len(included),agents=stats,comparisons=diffs)
    def all_better(roster,key=""):
        return all(views[g+key]["comparisons"][m]["passes"] for m in roster for g in families)
    ref=["frontier-initial","beam-09","beam-14"]
    criteria=dict(transfer=all_better(ref),shifted=all_better(ref,"-shift"),
         cumulative=all_better(ref+[f"after-{j}" for j in range(1,7)]),
         search=all_better(list(controller["PRIOR"])+["qwen"]+["beam-%02d"%i for i in range(18)]),
         combined=all_better([k for k in names if k!="frontier"]))
    check(read(root/"summary.json")==dict(groups=views,criteria=criteria),"summary mismatch")
    return dict(criteria=criteria,labels=len(names),cases=len(data))


def historical():
    source=ranges["m"]["bank"](Path("results"))
    rows=[source[k,p] for part in read(Path("results/unpriced-sequence.json")) for k,p in part]
    info=read(Path("results/read-order-check.json"))["verified"]["stage-5"]
    ranges["validate_gaps"](rows,read(Path("results/read-order/stage-5.json")),info)
    return rows,info


def plans():
    priority=read(Path("results/read-order/stage-5.json"))["static"]["prefix"]
    keep=[i for i in priority if i not in (2,11,3)]
    actions=read(Path("results/proof-game.json"))["actions"]
    return dict(original=actions[0],refit=actions[1],
                balanced=read(Path("results/read-order/balanced.json"))["adaptive"],
                analytic=dict(prefix=[2],test=2,cut=10**7,low=[11,3]+keep,high=[3,11]+keep))


def convert(sets):
    return {frozenset(i for i in range(12) if v>>i&1) for v in sets}


def certify_case(proto,record,doc,forms,players):
    n=1<<proto.h
    check(256%n==0 and len(record["store"])==n==record["paths"],"wrong path count")
    limits=forms.bounds(doc)
    low=0
    hits={"base":[],"full":[]}
    decisions={"base":"","full":""}
    peak=F(0)
    valid=0
    for row,(price,curve) in zip(record["store"],reader["observed"](proto),strict=True):
        check(len(row)==12 and all(type(t) is int for t in row),"reading type")
        peak=max(peak,max(abs(10**7*c-x) for c,x in zip(curve,row,strict=True)))
        truth=price<=proto.ref+proto.budget
        valid+=int(truth)
        activated=forms.observe(row,limits)
        check(all((forms.rows[z][-1]<0)==truth for z in activated),"wrong proof")
        for kind,evidence in (("full",activated),("base",activated&forms.fixed)):
            masks={forms.support[v] for v in evidence}
            hits[kind].append((row,masks))
            decisions[kind]+=str(int(truth)) if evidence else "?"
            if kind=="full":
                if 2048 in masks:
                    low+=1
                else:
                    # Every compatible order has bought {11,2} or
                    # {11,3} before any remaining certificate can fire.
                    low+=2+min(((v&~pair).bit_count() for v in masks for pair in (2052,2056)),default=10)
    check(peak<=10 and decisions==record["signs"],"incorrect physical data")
    bills={"compulsory":low}
    for kind,sample in hits.items():
        for label,p in players.items():
            bills[kind+"/"+label]=lib["cost"](p,sample)
        bills[kind+"/oracle"]=lib["static"](lib["stage"](sample),n)[0]
    check(bills==record["read"] and bills["full/refit"]>=low,"order or lower bound")
    return [(row,convert(H)) for row,H in hits["base"]],peak,valid


def read_study(root,folder,clocks):
    manifest=read(root/"run.json")
    small=manifest["fixtures"]
    names=list(controller["s"]["keys"](small))
    rows,prior=historical()
    rules=lib["Library"](read(Path("results/program-map.json"))["rules"])
    choices=plans()
    counts=Counter()
    peak=F(0)
    results={}
    report=read(folder/"summary.json")
    check({p.stem for p in (folder/"cases").glob("*.json")}==set(names),"case files")
    for family in families:
        target=[]
        weights=[]
        tally=Counter()
        raw_data=Counter()
        direct=Counter()
        contrasts={tag:{} for tag in ("refit","new_against_old","base_oracle","strong_oracle")}
        for index,key in enumerate(k for k in names if k.startswith(family+"-")):
            reference=read(root/"reference"/(key+".json"))["proof"]
            check(reference["spec"]==controller["s"]["regenerate"](manifest["seed"],key),"target changed")
            controller["s"]["verify"](reference)
            proto=controller["case"](reference)
            rec,times=controller["pull"](folder,clocks,"cases",key)
            check(key==rec["key"],"mixed tasks")
            for t in times.values():
                controller["timer"](t)
            group,err,valid=certify_case(proto,rec,reference,rules,choices)
            tally_keys=rec["read"]
            n=rec["paths"]
            weight=256//n
            counts.update(cases=1,passes=valid,paths=n,readings=12*n)
            peak=max(peak,err)
            target.extend(group)
            weights.extend([weight]*n)
            raw_data.update(tally_keys)
            for k,v in tally_keys.items():
                tally[k]+=weight*v
            for label,value in rec["signs"].items():
                direct[label]+=value.count("?")
            for tag,left,right in (("refit","full/refit","full/original"),
                    ("new_against_old","full/refit","base/original"),
                    ("base_oracle","base/oracle","base/original"),
                    ("strong_oracle","full/oracle","full/original")):
                contrasts[tag][key]=weight*(tally_keys[left]-tally_keys[right])
            if (index+1)%24==0:
                print(family,index+1,"terminal stores",flush=True)
        engine=ranges["Forward"](rows,target,2,weights)
        domain=engine.one(prior["optimal_gaps"],prior["adaptive"])
        actual=report["groups"][family]
        q=actual["original_range"]
        check([q["best"],q["worst"]]==domain["range"],"different transfer extremes")
        # Compare every distinct target partition of every tied gap.
        from bisect import bisect_right
        cuts=sorted({v for a,b in prior["optimal_gaps"] for v in [a,*(x[2] for x,h in target if a<x[2]<=b)]})
        expected=[]
        for t in cuts:
            i=bisect_right(engine.values,t)
            t1,min1,max1=engine.price([0],[i])
            t2,min2,max2=engine.price([i],[-1])
            check(int(t1[0]+t2[0])==prior["adaptive"],"nonoptimal cutoff")
            expected.append([t,int(min1[0]+min2[0]),int(max1[0]+max2[0])])
        check(q["partitions"]==expected and len(cuts)==domain["partitions"],"gap partitions")
        del engine
        result=dict(cases=len(contrasts["refit"]),paths=len(target),requests=direct,scaled=tally,
              raw=raw_data,original_range=q,lower_penalty=tally["compulsory"]-q["worst"],
              pairs={k:compare(d) for k,d in contrasts.items()})
        check(result==actual,"unmatched transfer evidence")
        results[family]=result
    goals={k:all(v["pairs"][k]["passes"] for v in results.values()) for k in contrasts}
    goals["uniform_reversal"]=all(v["lower_penalty"]>0 for v in results.values())
    check(goals==report["criteria"],"transfer conclusions")
    return dict(numbers=counts,peak=str(peak),criteria=goals)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True,type=Path)
    p.add_argument("--reads",type=Path)
    p.add_argument("--timing",type=Path)
    p.add_argument("--out",required=True,type=Path)
    cfg=p.parse_args()
    if cfg.reads:
        result=read_study(cfg.root,cfg.reads,cfg.timing)
    else:
        result=study(cfg.root)
    print(result,flush=True)
    with cfg.out.open("xb") as fp:
        fp.write(raw(result))
