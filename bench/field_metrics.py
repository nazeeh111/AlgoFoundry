"""Paired, instrument-level summaries of the prespecified field endpoints."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

from algofoundry.scan_search import read,save
from algofoundry.two_attempts import require


def trial_score(run):
    h=run["trials"]
    one=int(h[0]["success"])
    two=int(h[-1]["success"])
    return dict(one=one,two=two,loss=2-one-two,requested=len(h),
                distinct=run["distinct"],prefixes=run["prefixes"])


def tail(differences):
    """Count all sign assignments of the nonzero block differences exactly."""
    counts=Counter({0:1})
    for value in differences:
        if not value:
            continue
        extended=Counter()
        for t,n in counts.items():
            extended[t+value]+=n
            extended[t-value]+=n
        counts=extended
    observed=sum(differences)
    probability=Fraction(sum(n for t,n in counts.items() if t>=observed),sum(counts.values()))
    return str(probability)


def paired(entries,label,against):
    blocks=Counter()
    delta=[]
    for key,r in entries:
        d=r[against]["loss"]-r[label]["loss"]
        blocks[key.rsplit("-",1)[0]]+=d
        delta.append(d)
    p=tail(list(blocks.values()))
    return dict(saved=sum(delta),wins=sum(t>0 for t in delta),ties=delta.count(0),
                losses=sum(t<0 for t in delta),blocks=len(blocks),
                positive_blocks=sum(d>0 for d in blocks.values()),
                negative_blocks=sum(d<0 for d in blocks.values()),
                p=p,passes=bool(sum(delta)>0 and Fraction(p)<Fraction(1,20)))


def collect(root,frozen=True):
    settings=read(root/"run.json")
    keys=settings["keys"]
    lm={}
    if frozen:
        for file in sorted((root/"frozen").glob("*.json")):
            batch=read(file)
            require(not set(lm)&set(batch),"repeated LM log")
            lm.update(batch)
        require(set(keys)==set(lm),"missing LM trials")
    data=[]
    unknown=[]
    for key in keys:
        record=read(root/"cases"/(key+".json"))
        require(record["status"]=="success","unresolved gain")
        trials=record["agents"]
        if frozen:
            trials["qwen"]=lm[key]
        data.append((key,{name:trial_score(run) for name,run in trials.items()}))
        unknown.append((key,record["unknown"],record["reference"]["bits"]))
    return data,unknown


def aggregate(data):
    out={}
    for key,arms in data:
        for name,scores in arms.items():
            out.setdefault(name,Counter()).update(scores)
    return dict(cases=len(data),arms=out)


def stats(data,unknown):
    names=sorted(data[0][1])
    pairs={}
    splits=defaultdict(list)
    for key,arms in data:
        family,scale,size,rep,profile=key.split("-")
        for k in ("all",family,profile,"s"+size,"scale"+scale,family+"-"+profile,
                  family+"-largest" if size=="9" else family+"-smaller"):
            splits[k].append((key,arms))
    for k in ("heat","aperture","heat-shift","aperture-shift","all"):
        entries=splits[k]
        pairs[k]={other:paired(entries,"trained",other) for other in names if other!="trained"}
    def wins(which,opponents):
        return all(pairs[k][a]["passes"] for k in which for a in opponents)
    families=["heat","aperture"]
    agents=[k for k in names if k.startswith(("puct-","discrepancy-","beam-")) or
            k in ("random","portfolio","knn","qwen")]
    classical=["initial","damped","damped_floor","next_phase","distance","residual","inverse","quadratic"]
    verdict=dict(transfer=wins(families,["initial"]),
                 cumulative=wins(families,["initial","stage-1","stage-3"]),
                 shifted=wins(["heat-shift","aperture-shift"],["initial"]),
                 controls=wins(families,agents+classical),
                 all_comparators=wins(families,[a for a in names if a!="trained"]))
    if "qwen" not in names:
        verdict.update(controls=None,all_comparators=None)
    searches={}
    for group in ("all",*families):
        rows=[r for r in unknown if group=="all" or r[0].startswith(group+"-")]
        metrics={}
        for method in rows[0][1]:
            values=Counter()
            for _,runs,d in rows:
                r=runs[method]
                values.update(r["work"])
                values.update(successes=int(r["status"]=="success"),
                    cap=int(r["status"]=="cap"),policy_optimal=int(r.get("from_policy",False)),
                    trials=len(r.get("attempts",[])),prefixes=r.get("nodes",0),
                    guess_correct=int(r.get("guess")==d))
            metrics[method]=values
        searches[group]=dict(count=len(rows),depths=sorted(Counter(d for _,_,d in rows).items()),
                             methods=metrics)
    return dict(subsets={k:aggregate(v) for k,v in splits.items()},pairs=pairs,
                criteria=verdict,precision=searches)


def effort(root,timing,frozen=True):
    rows=read(root/"run.json")["keys"]
    times=[read(timing/"cases"/(k+".json")) for k in rows]
    def reduce(items):
        return {k:dict(total=sum(v[k] for v in items),median=median(v[k] for v in items))
                for k in ("cpu","wall")}
    report={kind:{name:reduce([v[kind][name] for v in times]) for name in times[0][kind]}
            for kind in ("agents","unknown")}
    for name in ("real","state"):
        report[name]=reduce([v[name] for v in times])
    if frozen:
        batches=[read(p) for p in sorted((timing/"frozen").glob("*.json"))]
        report["qwen"]=dict(batches=len(batches),generation=reduce([r["time"] for r in batches]),
            setup=reduce([r["setup"] for r in batches]),
            prefix=[read(p) for p in sorted(timing.glob("qwen-load-*.json"))],
            **{k:sum(x[k] for x in batches) for k in ("tokens","padded","prompts")})
    return report


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--timing",type=Path)
    p.add_argument("--without-qwen",action="store_true")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    summary=stats(*collect(args.root,not args.without_qwen))
    save(args.out,summary)
    if args.timing:
        save(args.timing/"total.json",effort(args.root,args.timing,not args.without_qwen))
    print(summary["criteria"])
