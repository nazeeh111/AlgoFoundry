"""Compare each leave-one-out direction with a restored, two-axis refit."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
from math import comb
from fractions import Fraction

from algofoundry.intervention import restore,contacts,bridge,best
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration,prepare,digest_model
from algofoundry.two_attempts import Policy,require


def panel(rows,base,entries,tasks):
    before=restore(rows,entries,tasks)
    final=entries[-1]["updates"]
    prior=Policy.load(final[-2]["chosen"])
    target=Policy.load(final[-1]["proposed"])
    cert=final[-1]["certificate"]
    require(base==Policy.load(final[-1]["chosen"]),"unexpected baseline")
    scores,work=contacts(before,prior,target,cert)
    return before,cert["loss"],scores,work


def endpoint(row):
    return row["history"][-1]["turns"][-1][2]+sum(not v["success"] for v in row["prediction"])


def random_best(values,k):
    """Exact law of the minimum of a uniform k-subset of interventions."""
    counts=Counter(values)
    total=comb(len(values),k)
    remaining=len(values)
    result={}
    for v in sorted(counts):
        count=comb(remaining,k)-comb(remaining-counts[v],k)
        if count:
            result[v]=count
        remaining-=counts[v]
    require(sum(result.values())==total,"subset count")
    return dict(count=total,minima=result,mean=str(Fraction(sum(v*n for v,n in result.items()),total)))


def evaluate(original,base,loss,rows,selected):
    reports=[]
    for j in selected:
        row=rows[j]
        end=Policy.load(row["model"])
        direct=endpoint(row)
        record=bridge(original,base,end)
        new=loss if record["same"] else record["certificate"]["loss"]
        require(new<=min(loss,direct),"refit lost an endpoint")
        reports.append(dict(index=j,task=row["key"],direct=direct,restored=new,
            selection_cost=row["history"][-1]["evaluations"]+len(row["prediction"]),
            fresh=sum(map(len,record["new"].values())),update=record))
    i=best(loss,[r["restored"] for r in reports])
    if i<0:
        winner=base
    else:
        winner=Policy.load(reports[i]["update"]["chosen"])
    return winner,reports


def run(inputs,trained,omissions,out,timing,all_cases=False):
    out.mkdir(exist_ok=False,parents=True)
    mark=clock()
    rows=read(inputs)
    entries=[read(trained/f"stage-{j}.json") for j in range(1,6)]
    base=Policy.load(read(trained/"checkpoint-5.json"))
    tasks=[prepare(r) for r in rows]
    work={"prepare":duration(mark)}
    mark=clock()
    original,loss,scores,extra=panel(rows,base,entries,tasks)
    selected=[s["index"] for s in scores if s["gap"]]
    require(len(selected)==3,"unexpected number of strict contacts")
    save(out/"contacts.json",dict(loss=loss,scores=scores,extra=extra,selected=selected))
    work["diagnostic"]=duration(mark)
    print("strict",selected,"extra",sum(map(len,extra["new"].values())),flush=True)
    records=read(omissions/"all.json")["rows"]
    require(len(records)==len(rows) and all(k["key"]==r["key"] for k,r in zip(rows,records)),
            "different removal studies")
    mark=clock()
    winner,logs=evaluate(original,base,loss,records,selected)
    save(out/"proposals.json",logs)
    save(out/"weights.json",winner.export())
    work["selected"]=duration(mark)
    print("restored",[(r["index"],r["direct"],r["restored"],r["fresh"]) for r in logs],flush=True)
    if all_cases:
        start=clock()
        already={r["index"]:r for r in logs}
        effects=[]
        for j in range(len(records)):
            if j in already:
                v=already[j]
            else:
                _,[v]=evaluate(original,base,loss,records,[j])
            effects.append(v)
            if not (j+1)%50:
                print(j+1,Counter(t["restored"] for t in effects),flush=True)
        summary=dict(subset=selected,baseline=loss)
        for mode in ("direct","restored"):
            base_values=[z[mode] for z in effects]
            summary[mode]=dict(frequencies=dict(Counter(base_values)),
                random=random_best([min(t,loss) for t in base_values],len(selected)),
                best=min(base_values),winners=[i for i,v in enumerate(base_values) if v==min(base_values)])
        summary.update(fresh=sum(v["fresh"] for v in effects),
                       unique_evaluations=sum(len(t.log) for t in tasks))
        work["other_proposals"]=duration(start)
        save(out/"comparisons.json",effects)
        save(out/"summary.json",summary)
        print(summary,flush=True)
    save(timing,work)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--trained",type=Path,default=Path("results/correction/fits/continuous"))
    p.add_argument("--omissions",type=Path,default=Path("results/omissions"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--all-cases",action="store_true")
    run(**vars(p.parse_args()))
