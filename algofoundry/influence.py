"""Measure the effect of removing one example, including every optimal tie."""
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
import argparse

from .deletions import refits, resolve
from .scan_search import read, save
from .trace_fit import LIMIT, encode, learn, minimum, point, value, windows, winners
from .train_correction import clock, duration, prepare, split, summary, witness
from .two_attempts import (START, EXPLORE, Policy, Segment, interpolate, require)


def stability(groups, fits, top=LIMIT):
    """Summarize unavoidable gaps and how many deletions can change a winner."""
    base = fits[0]
    require(len(groups)==len(fits)-1 and all(v.unresolved is None for v in fits),
            "unresolved deletion")
    delta = [base.loss-v.loss for v in fits[1:]]
    gaps = sum(delta)-base.loss
    require(all(0<=u<=2 for u in delta) and gaps>=0, "inconsistent marginal losses")
    # Among full minimizers, a two-unit gap occurs precisely on examples
    # with marginal two where the first attempt succeeds.
    aux = [b._replace(known=int(k==2 and b.loss==1 and not b.known))
           for k,group in zip(delta,groups) for b in group]
    stats = minimum(aux,top)
    require(stats.loss==base.loss and stats.count==sum(base.counts), "changed optimal set")
    shift = gaps-delta.count(2)
    low,high = stats.least+shift,stats.most+shift
    require((gaps+1)//2<=low<=high<=gaps, "inconsistent disruption")
    best,typical,worst = 0,Fraction(),0
    for k,v in zip(delta,fits[1:]):
        sizes = [j for j,t in enumerate(v.counts) if t]
        require(min(sizes)>=k, "impossible omission")
        best += sizes[0]
        worst += sizes[-1]
        typical += Fraction(sum(j*t for j,t in enumerate(v.counts)),sum(v.counts))
    chosen = sum(v.omitted_loss for v in fits[1:])
    effects = [k-point(g,*base.chosen)[0] for k,g in zip(delta,groups)]
    require(sum(effects)==gaps and all(0<=e<=2 for e in effects), "inconsistent gaps")
    require(best>=base.loss+gaps and best<=chosen<=worst,"invalid omitted loss")
    return dict(loss=base.loss,optima=sum(base.counts),total_gap=gaps,
                marginal_counts=[delta.count(k) for k in range(3)],
                disrupted=dict(least=low,most=high,chosen=sum(u>0 for u in effects),
                    mean=str(Fraction(stats.total,stats.count)+shift),least_at=[stats.x,stats.y]),
                omitted=dict(least=best,most=worst,chosen=chosen,mean=str(typical)),
                different=sum(v.chosen!=base.chosen for v in fits[1:]),
                unstable_ties=sum(sum(w>0 for w in v.counts)>1 for v in fits[1:]))


def reach(segment,task):
    """Enumerate reachable first and retry intervals, skipping duplicate prices."""
    known = {}
    def visit(x,j):
        leaf = task.walk(lambda row:int(value(segment.branch(row),x,segment.top)>0),j)
        if leaf.path not in known:
            known[leaf.path] = segment.record(task,leaf.path)
        return known[leaf.path]
    x = 0
    while x<=segment.top:
        first = visit(x,None)
        (l,r),_ = windows(first,segment.top)
        require(l==x, "nonconsecutive interval")
        if not first.success:
            for j in winners(first.repair,segment.top):
                a = x
                while a<=r:
                    second = visit(a,j)
                    _,alt = windows(second,segment.top)
                    cut, = [b for k,t,b in alt if k==j and t<=a<=b]
                    a = cut+1
        x = r+1
    return known


def fresh(tasks):
    # Only immutable geometry can cross the boundary between methods.
    from copy import copy
    result = []
    for original in tasks:
        require(not original.log and not original.nodes and not original.feedback,"dirty initial task")
        result.append(copy(original))
        result[-1].log,result[-1].feedback,result[-1].nodes = {},{},{}
    return result


def study(segment,source,external=()):
    """Compare log-based fitting and exhaustive reachability on the same endpoints."""
    times = {}
    reports = {}
    closures = {}
    exhaustive = sum(1<<task.h for task in source)
    target = None
    if external:
        tick = clock()
        held = fresh(external)
        target = [encode(reach(segment,t).values(),segment.top) for t in held]
        times["external"] = duration(tick)
        reports["external"] = summary(held)
    full = None
    for method in ("reachable","batch","capped"):
        tasks = fresh(source)
        def play(i,x,y):
            return segment.play(tasks[i],x,y)
        book = [{} for t in tasks]
        tick = clock()
        if method=="reachable":
            book = [reach(segment,t) for t in tasks]
            groups = [encode(b.values(),segment.top) for b in book]
            optimal = minimum((row for g in groups for row in g),segment.top)
            history = []
        else:
            optimal,history = learn(book,play,top=segment.top,capped=method=="capped")
        times[method] = {"fit":duration(tick)}
        partial = summary(tasks)
        tick = clock()
        if method=="reachable":
            preliminary = refits(groups,segment.top,settled=True)
            rounds = []
        else:
            preliminary,rounds = resolve(book,play,segment.top)
        times[method]["close"] = duration(tick)
        require(preliminary[0].chosen==(optimal.x,optimal.y) and optimal.loss==preliminary[0].loss,
                "full fit changed after omissions")
        if method=="reachable":
            full = preliminary
        else:
            require(full==preliminary,"partial fit differs from forward enumeration")
        reports[method] = dict(learning=partial,closed=summary(tasks),batches=history,closure=rounds)
        if method=="capped":
            groups = [encode(b.values(),segment.top) for b in book]
            tick = clock()
            fits = refits(groups,segment.top,target=target)
            effect = stability(groups,fits,segment.top)
            times["effects"] = duration(tick)
            winner = interpolate(segment.a,segment.b,optimal.x,optimal.y,segment.top)
            stable = interpolate(segment.a,segment.b,*effect["disrupted"]["least_at"],segment.top)
            closures = dict(chosen=winner.export(),stable=stable.export(),summary=effect,
                            records=[asdict(row) for row in fits],traces=[witness(t,0) for t in tasks])
    return dict(start=segment.a.export(),end=segment.b.export(),all_paths=exhaustive,
                top=segment.top,methods=reports,**closures),times


def run(inputs,fit,out,cost):
    rows = read(inputs)
    groups = split(rows)
    out.mkdir(parents=True,exist_ok=False)
    cost.mkdir(parents=True,exist_ok=False)
    start = clock()
    samples = [prepare(r) for r in rows]
    n = sum(map(len,groups[:3]))
    train,dev = samples[:n],samples[n:]
    save(cost/"preparation.json",duration(start))
    learned = Policy.load(read(fit/"checkpoint-3.json"))
    for label,axis,source,rest in (
        ("bias",Segment(START,EXPLORE),train,dev),
        ("shape",Segment(START,Policy.axis("inverse","distance")),train,dev),
        ("calibrate",Segment(START,learned),dev,()),
        ("retune",Segment(learned,EXPLORE),dev,()),
        ("combined",Segment(START,EXPLORE),samples,())):
        report,elapsed = study(axis,source,rest)
        save(out/f"{label}.json",dict(report,source=[r["key"] for r in
             (rows if source is samples else rows[:n] if source is train else rows[n:])]))
        save(cost/f"{label}.json",elapsed)
        print(label,report["summary"],{m:e["learning"]["measured"] for m,e in
              report["methods"].items() if m!="external"},flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    for name in ("fit","out","cost"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
