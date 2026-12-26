"""Factorial retrospective study. Identify which added proofs change the fit.

Add the single-reading test alone, and separately add all new tests
using exactly two readings. Rank all four fits using every verifier.
Compare only the initial two samples and the already observed fields.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from algofoundry.positive import caps,menu
from algofoundry.query_order import teach,Plan,charge,unresolved,prefix_costs
from algofoundry.readout import COUNT,catalog,require,supports
from algofoundry.train_correction import read,save,clock,duration


ARMS=("original","single","pairs","both")
FITS=("stage-5","balanced")


def tables():
    old=set(catalog())
    extra=set(menu())-old
    single={v for v in extra if supports(v).bit_count()==1}
    require(len(single)==1 and all(supports(v).bit_count()==2 for v in extra-single),"menu")
    variants=(old,old|single,old|(extra-single),old|extra)
    return [(supports(r),[(i,x) for i,x in enumerate(r[:-1]) if x],
            sum((1<<j) for j,g in enumerate(variants) if r in g)) for r in menu()]


def active(x,price,forms):
    hit=[set() for _ in ARMS]
    for (mask,row,where),b in zip(forms,price,strict=True):
        if sum(x[i]*u for i,u in row)<=b:
            for j,h in enumerate(hit):
                if where>>j&1:
                    h.add(mask)
    return tuple(tuple(sorted(h)) for h in hit)


def cuts(geometry):
    mu=F(geometry["real"])*(1<<geometry["bits"])
    return caps(mu,mu*F(geometry["spec"]["tolerance"]),menu())


def cast(rows,models):
    return {name:sum(charge(w,x,h) for x,h in rows) for name,w in models.items()}


def learn(forms,folder):
    prices={r["task"]:cuts(r["geometry"]) for r in read("results/measurement-model/batch.json")}
    bank={(k,p):(x,active(x,prices[k],forms)) for k,p,x in read("results/read-store/observations.json")}
    stronger=read(folder/"fit.json")
    require(stronger["rules"]==list(map(list,menu())),"changed proof set")
    allfits={}
    times={}
    actors={}
    series={"stage-5":sum(read("results/unpriced-sequence.json"),[]),
            "balanced":read("results/unpriced/balanced.json")["inputs"]}
    for s,keys in series.items():
        dataset=[bank[tuple(k)] for k in keys]
        rows={}
        allfits[s]={}
        for i,mode in enumerate(ARMS):
            samples=[(x,h[i]) for x,h in dataset]
            rows[mode]=samples
            key=s+"/"+mode
            stamp=clock()
            fit=teach(samples)
            times[key]=duration(stamp)
            if mode=="original":
                require(fit==read("results/read-order/"+s+".json"),"changed old results")
            if mode=="both":
                require(fit==stronger["fits"][s],"changed stronger results")
            actors[key]=Plan.load(fit["adaptive"])
            allfits[s][mode]=dict(fit=fit)
            print(key,fit["reads"],fit["adaptive"]["prefix"],fit["adaptive"]["cut"],flush=True)
        local={name:q for name,q in actors.items() if name.startswith(s+"/")}
        for mode,examples in rows.items():
            allfits[s][mode]["cross"]=cast(examples,local)
    return allfits,actors,times


def assess(actors,forms,family,folder):
    total={k:Counter() for k in ARMS}
    raw={k:Counter() for k in ARMS}
    records={}
    for k in read("results/fields/run.json")["keys"]:
        if not k.startswith(family+"-"):
            continue
        item=read("results/read-transfer/"+k+".json")
        orig=read("results/fields/cases/"+k+".json")
        borders=cuts(dict(orig["reference"],spec=orig["spec"]))
        values=[(x,active(x,borders,forms)) for x in item["stored"]]
        records[k]={}
        for i,mode in enumerate(ARMS):
            examples=[(x,h[i]) for x,h in values]
            result=cast(examples,actors)
            sets=[h for x,h in examples]
            pending=unresolved(sets,COUNT).sum(axis=1)
            value,order=prefix_costs(pending)[-1]
            result["oracle"]=value
            result["direct"]=int(pending[-1])
            raw[mode].update(result)
            total[mode].update({k:v*(256//len(sets)) for k,v in result.items()})
            records[k][mode]=dict(result,order=order)
    verify=read(folder/(family+".json"))["scaled"]
    require(total["original"]["oracle"]==verify["old_oracle"] and
            total["both"]["oracle"]==verify["oracle"] and
            total["both"]["stage-5/both"]==verify["stage-5"] and
            total["original"]["stage-5/original"]==verify["old_menu"],"interpreter disagreement")
    return dict(raw=raw,scaled=total,records=records)


def run(root,out,timing):
    out.mkdir(exist_ok=False,parents=True)
    stamp=clock()
    forms=tables()
    fits,actors,times=learn(forms,root)
    times["all_training"]=duration(stamp)
    save(out/"fit.json",fits)
    for fam in ("heat","aperture"):
        tick=clock()
        result=assess(actors,forms,fam,root)
        times[fam]=duration(tick)
        print(fam,{k:t["oracle"] for k,t in result["scaled"].items()},flush=True)
        save(out/(fam+".json"),result)
    save(timing,times)


if __name__=="__main__":
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("--root",type=Path,default=Path("results/positive"))
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--timing",type=Path,required=True)
    run(**vars(arg.parse_args()))
