"""Stress test after revealing the field panel. No prospective claims.

Use the same information costs. The verifier may now use nonnegativity
and make a decision with a single observed value. All fixed and adaptive
orders are refit, including a new per-task hindsight oracle.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from algofoundry.positive import caps,menu,run,usable
from algofoundry.query_order import Plan,teach,unresolved,prefix_costs
from algofoundry.readout import COUNT,require
from algofoundry.train_correction import clock,duration,read,save
from .fit_order import models


def thresholds(row):
    ref=F(row["real"])*(1<<row["bits"])
    return caps(ref,ref*F(row["spec"]["tolerance"]),menu())


def train():
    tick=clock()
    cuts={r["task"]:thresholds(r["geometry"]) for r in read("results/measurement-model/batch.json")}
    store={(k,p):(x,usable(x,cuts[k])[1]) for k,p,x in read("results/read-store/observations.json")}
    history=read("results/unpriced-sequence.json")
    balanced=read("results/unpriced/balanced.json")["inputs"]
    work={"prepare":duration(tick)}
    fits={}
    for k,seq in (("stage-5",sum(history,[])),("balanced",balanced)):
        tick=clock()
        fits[k]=teach([store[tuple(key)] for key in seq])
        work[k]=duration(tick)
        print(k,fits[k]["reads"],fits[k]["adaptive"],fits[k]["queries"],flush=True)
    return fits,work


def panel(fits):
    actors=models(fits)
    actors.update(original=Plan.load(read("model/read-order.json")),
                  original_fixed=Plan.load(read("results/read-order/stage-5.json")["static"]))
    return actors


def case(key,actors):
    p=read(f"results/fields/cases/{key}.json")
    data=read(f"results/read-transfer/{key}.json")
    limits=thresholds(dict(p["reference"],spec=p["spec"]))
    bills={k:0 for k in actors}
    counts=Counter()
    hits=[]
    direct=dict(data["direct"])
    high=(F(p["reference"]["real"])*(1<<p["reference"]["bits"])*(1+F(p["spec"]["tolerance"])))
    n=data["paths"]
    for i,(x,v) in enumerate(zip(data["stored"],data["verdict"],strict=True)):
        y,s=usable(x,limits)
        if v=="?":
            require(y is None or y==(direct[i]<=high),"incorrect extra verdict")
        else:
            require(y is (v=="1"),"lost an earlier proof")
        hits.append(s)
        counts[min((m.bit_count() for m in s),default=0)]+=1
        for name,plan in actors.items():
            a,b,c=run(plan,x.__getitem__,limits)
            require(a is y,"incorrect deployed decision")
            bills[name]+=b
    require(n==sum(counts.values()) and 256%n==0,"record count")
    bill,order=prefix_costs(unresolved(hits,COUNT).sum(axis=1))[-1]
    bills["oracle"]=bill
    bills["lower"]=sum((k or COUNT)*v for k,v in counts.items())
    bills["old_menu"]=data["actors"]["stage-5"]["total"]
    bills["old_oracle"]=data["actors"]["oracle"]["total"]
    return dict(costs=bills,oracle=order,counts=sorted(counts.items()),n=n)


def main(out,timing):
    out.mkdir(parents=True,exist_ok=False)
    fits,work=train()
    save(out/"fit.json",dict(fits=fits,rules=menu()))
    actors=panel(fits)
    results={}
    for fam in ("heat","aperture"):
        tick=clock()
        total=Counter()
        raw=Counter()
        for k in read("results/fields/run.json")["keys"]:
            if k.startswith(fam+"-"):
                row=case(k,actors)
                results[k]=row
                raw.update(row["costs"])
                total.update({k:t*(256//row["n"]) for k,t in row["costs"].items()})
        require(len([k for k in results if k.startswith(fam+"-")])==216,"incomplete panel")
        work[fam]=duration(tick)
        save(out/(fam+".json"),dict(raw=raw,scaled=total))
        print(fam,dict(total),work[fam],flush=True)
    save(out/"detail.json",results)
    save(timing,work)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    main(**vars(p.parse_args()))
