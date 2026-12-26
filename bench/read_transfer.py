"""Run frozen measurement orders after the filter comparison has closed."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from functools import reduce
from hashlib import sha256
from itertools import product
from math import gcd
from pathlib import Path
from typing import Iterable

from algofoundry.dispatch import COUNT,ERROR,Q,catalog,lookup,thresholds
from algofoundry.fields import suite
from algofoundry.precision_search import prepare_problem
from algofoundry.query_order import Plan,prefix_costs,proofs,unresolved
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import Task,require
from bench.fit_order import models

NAMES=[*(f"stage-{i}" for i in range(1,6)),"balanced"]
PRIMARY="stage-5"
SEED="a9835f1b69acbc6c37a9531bc0c77f8c52b756a2"
WIDTH=256


def exact_tail(blocks: Iterable[int]):
    """Count signs by the generating polynomial of subset sums.

    Pack nonnegative coefficients into one integer. Use an extra bit
    so the sum of any subset of coefficients also fits in a digit.
    """
    deltas=[k for k in blocks if k]
    if not deltas:
        return F(1)
    require(all(type(t) is int for t in deltas),"block differences must be integral")
    unit=reduce(gcd,deltas,0)
    a=[abs(k)//unit for k in deltas]
    budget=sum(-t//unit for t in deltas if t<0)
    reflected=budget*2>sum(a)
    if reflected:
        budget=sum(a)-budget-1
    count=0
    if budget>=0:
        base=len(a)+1
        mask=(1<<((budget+1)*base))-1
        slots=1
        for k in sorted(a):
            if k>budget:
                break
            slots=(slots+(slots<<(k*base)))&mask
        count=slots%((1<<base)-1)
    p=F(count,1<<len(deltas))
    return 1-p if reflected else p


def compare(records,name):
    blocks=Counter()
    scores=[]
    for r in records:
        d=(r["actors"][name]["total"]-r["actors"][PRIMARY]["total"])*(WIDTH//r["paths"])
        blocks[r["key"].rsplit("-",1)[0]]+=d
        scores.append(d)
    p=exact_tail(blocks.values())
    return dict(savings=sum(scores),wins=sum(t>0 for t in scores),ties=scores.count(0),
                losses=sum(t<0 for t in scores),blocks=len(blocks),p=str(p),
                positive=sum(t>0 for t in blocks.values()),negative=sum(t<0 for t in blocks.values()),
                passes=sum(scores)>0 and p<F(1,20))


def summarize(rows):
    actors=sorted(rows[0]["actors"])
    groups={}
    for label in ("all","heat","aperture","heat-shift","aperture-shift"):
        family,*shift=label.split("-")
        group=[r for r in rows if label=="all" or
               (r["key"].startswith(family+"-") and (not shift or r["key"].endswith("-shift")))]
        counts={k:sum(r["actors"][k]["total"] for r in group) for k in actors}
        equal={k:sum(r["actors"][k]["total"]*(WIDTH//r["paths"]) for r in group) for k in actors}
        pairs={k:compare(group,k) for k in actors if k!=PRIMARY}
        groups[label]=dict(cases=len(group),paths=sum(r["paths"] for r in group),
            requested=sum(len(r["direct"]) for r in group),raw=counts,scaled=equal,
            proof_checks={k:sum(r["actors"][k]["checks"] for r in group)
                          for k in actors if "checks" in group[0]["actors"][k]},comparisons=pairs)
    def wins(*opponents,shift=False):
        return all(groups[k+("-shift" if shift else "")]["comparisons"][j]["passes"]
                   for k in ("heat","aperture") for j in opponents)
    fixed=["stage-5-static","balanced-static"]
    transfer=wins(*fixed)
    return dict(groups=groups,criteria=dict(adaptive=transfer,oracle=transfer and wins("oracle"),
        cumulative=transfer and wins("stage-1","stage-3"),
        specific=transfer and wins("reset","analytic","balanced"),shift=wins(*fixed,"analytic",shift=True)))


def policy_store():
    result=models({k:read(f"results/read-order/{k}.json") for k in NAMES})
    require(result[PRIMARY]==Plan.load(read("model/read-order.json")),"deployment mismatch")
    require(read("results/read-store/inequalities.json")==dict(scale=Q,error=ERROR,
            coefficients=list(map(list,catalog()))),"proof menu mismatch")
    return result


def baselines(store,cuts):
    hits=[proofs(x,cuts) for x in store]
    lower=sum(min(map(int.bit_count,h),default=COUNT) for h in hits)
    value,sequence=prefix_costs(unresolved(hits,COUNT).sum(axis=1))[-1]
    return dict(oracle=dict(total=value,order=list(sequence)),lower=dict(total=lower))


def run_case(key,task,plans):
    """Expose only one callable per vector to each deployed program."""
    mark=clock()
    paths=list(product((0,1),repeat=task.h))
    origin=task.gain*task.opt.real
    budget=task.gain*task.opt.limit-origin
    readings=[]
    for p in paths:
        fetch=lookup(task,p)
        readings.append([fetch(i) for i in range(COUNT)])
    timing=dict(store=duration(mark),programs={})
    mark=clock()
    caps=thresholds(origin,budget)
    midpoint=(Q*((origin+budget).__floor__()+F(1,2)-origin)/budget).__floor__()
    boards={**plans,"integer":replace(plans["analytic"],cut=midpoint)}
    timing["bounds"]=duration(mark)
    actors={}
    decisions=None
    for name in sorted(boards,key=lambda a:sha256(f"{key}/{a}".encode()).digest()):
        policy=boards[name]
        mark=clock()
        bills=[policy.infer(x.__getitem__,caps) for x in readings]
        timing["programs"][name]=duration(mark)
        verdict=[v for v,_,_ in bills]
        if decisions is None:
            decisions=verdict
        require(verdict==decisions,"different prices requested or different verdict")
        actors[name]=dict(total=sum(k for _,k,_ in bills),checks=sum(z for _,_,z in bills),
                          hist=sorted(Counter(k for _,k,_ in bills).items()))
    require(not task.log and task.submissions==0,"terminal query before comparison closed")
    stamp=clock()
    direct=[[i,task.submit(paths[i]).cost] for i,d in enumerate(decisions) if d is None]
    timing["requested"]=duration(stamp)
    # No inference or program selection takes place below this line.
    stamp=clock()
    actors.update(baselines(readings,caps))
    timing["hindsight"]=duration(stamp)
    other=Task(task.opt,task.gain.bit_length()-1)
    for p in paths:
        other.split(p[:-1])
    stamp=clock()
    prices=[other.submit(p) for p in paths]
    timing["all_prices"]=duration(stamp)
    for i,d in enumerate(decisions):
        if d is not None:
            require(d==prices[i].success,"incorrect proof on "+key)
    require(all(prices[i].cost==a for i,a in direct),"changed direct price")
    verdict="".join("?" if d is None else str(int(d)) for d in decisions)
    return dict(key=key,paths=len(paths),actors=actors,direct=direct,stored=readings,verdict=verdict),timing


def run(fields,out,timing,fixture):
    settings=read(fields/"run.json")
    seed="fixtures" if fixture else SEED
    if not fixture:
        a=read(fields/"audit.json")
        s=read(fields/"summary.json")
        require(a["cases"]==432 and a["controllers"]==41 and
                len(s["subsets"]["all"]["arms"])==41,"score all controllers first")
    items=list(suite(seed,fixture))
    require(settings["seed"]==seed and settings["fixtures"]==fixture and
            settings["keys"]==[r["key"] for r in items],"different field schedule")
    out.mkdir(parents=True,exist_ok=True)
    timing.mkdir(parents=True,exist_ok=True)
    tick=clock()
    plans=policy_store()
    load=duration(tick)
    if not (timing/"setup.json").exists():
        save(timing/"setup.json",load)
    rows=[]
    for i,spec in enumerate(items,1):
        k=spec["key"]
        dest=out/(k+".json")
        stamp=timing/dest.name
        if dest.exists() and stamp.exists():
            require(read(stamp)["digest"]==sha256(dest.read_bytes()).hexdigest(),"changed receipt")
            row=read(dest)
        else:
            t=clock()
            depth=read(fields/"cases"/dest.name)["reference"]["bits"]
            opt,_=prepare_problem(spec["spec"])
            task=Task(opt,depth)
            setup=duration(t)
            row,taken=run_case(k,task,plans)
            save(dest,row)
            save(stamp,dict(prepare=setup,digest=sha256(dest.read_bytes()).hexdigest(),**taken))
        require(row["key"]==k,"incorrect input")
        rows.append(row)
        if i%24==0:
            print(i,"store audits completed",flush=True)
    require(sum(r["paths"] for r in rows)==(72 if fixture else 36288),"path count")
    summary=summarize(rows)
    save(out/"summary.json",summary)
    print(summary["criteria"],flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--fields",type=Path,default=Path("results/fields"))
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--timing",type=Path,required=True)
    cli.add_argument("--fixture",action="store_true")
    run(**vars(cli.parse_args()))
