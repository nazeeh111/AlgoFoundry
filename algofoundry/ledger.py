"""Retrospectively find the shortest extension of a fixed experimental log.

An adversary asks for a still-uncertain optimizer of a single-case deletion.
Each reply either forces specific trials or supplies a covering inequality.
A minimum discrete cover proposes the next log. Discovery and independent
verification may both need more outcomes than are retained in the log.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import argparse

from .deletions import refits
from .scan_search import read, save
from .trace_fit import encode
from .train_correction import prepare, clock, duration
from .two_attempts import Segment, Policy, require


def minimum_cover(conditions,preferred=(),*,order=None):
    """An exact, exponential search. Collapse identical columns with capacity."""
    if not conditions:
        return set()
    need = tuple(t for t,c in conditions)
    labels = sorted(set().union(*(table.keys() for _,table in conditions)))
    require(all(t>0 and sum(a.values())>=t for t,a in conditions),"unsatisfiable request")
    groups = defaultdict(list)
    for label in labels:
        column = tuple(min(b,row.get(label,0)) for b,row in conditions)
        groups[column].append(label)
    def rank(label):
        return (label not in preferred,0 if order is None else order(label),label)
    for values in groups.values():
        values.sort(key=rank)
    keys = sorted(groups,key=lambda c:(-sum(c),rank(groups[c][0])))
    limits = tuple(len(groups[k]) for k in keys)
    choices = [[j for j,v in enumerate(keys) if v[h]] for h in range(len(need))]

    @lru_cache(maxsize=None)
    def take(demand,capacity,remaining):
        if not any(demand):
            return ()
        if not remaining:
            return None
        pivot = min((i for i,m in enumerate(demand) if m),key=lambda i:
                    sum(capacity[j]>0 for j in choices[i]))
        candidates = []
        for j in choices[pivot]:
            if capacity[j]:
                projected = tuple(min(a,b) for a,b in zip(demand,keys[j]))
                candidates.append((-sum(projected),j,projected))
        tried = []
        for _,j,pattern in sorted(candidates):
            # If a larger available contribution is also used later, swap
            # the order. Otherwise it can replace this one with no cost.
            if any(all(v<=w for v,w in zip(pattern,earlier)) for earlier in tried):
                continue
            tried.append(pattern)
            cap = list(capacity)
            cap[j]-=1
            next_state = tuple(a-b for a,b in zip(demand,pattern))
            hit = take(next_state,tuple(cap),remaining-1)
            if hit is not None:
                return (j,)+hit
        return None

    for size in range(len(labels)+1):
        solution = take(need,limits,size)
        if solution is not None:
            counts = Counter(solution)
            return {label for j,m in counts.items() for label in groups[keys[j]][:m]}
    raise ValueError("no feasible acquisition set")


def necessary(runs,initial,additional,skip,target):
    """Generate constraints violated by the current log at a single challenger."""
    actual = sum(not z.success for i,seq in enumerate(runs) if i!=skip for z in seq)
    require(actual>=target,"wrong minimum")
    if actual==target:
        # A true optimum must have a known replay on every task, including
        # the omitted one, to determine all its predictions.
        for i,seq in enumerate(runs):
            for t in seq:
                q = i,t.path
                if q not in initial and q not in additional:
                    yield 1,{q:1}
        return
    for early in (True,False):
        rhs = target+1
        row = Counter()
        for i,seq in enumerate(runs):
            if i==skip or seq[0].success:
                continue
            first = i,seq[0].path
            second = i,seq[1].path
            row[first] += 1
            if not seq[1].success:
                a = first in initial or first in additional
                b = second in initial or second in additional
                # The cost enforced by a second failure is min(a,b).
                row[first if a<b or (a==b and early) else second] += 1
        for label in list(row):
            if label in initial:
                rhs -= row.pop(label)
        require(sum(m for t,m in row.items() if t in additional)<rhs,"ineffective cut")
        yield rhs,dict(row)


def solve(pool,initial,costs,segment,preferred=()):
    """Find a minimum log, given independently computed deletion optima."""
    require(len(costs)==len(pool),"one benchmark loss per omission")
    touched = {i:set() for i in range(len(pool))}
    cache = {}
    for i,path in sorted(initial):
        t = pool[i].submit(path)
        cache[i,path] = segment.record(pool[i],t.path)
        touched[i].add(t.path)
    @lru_cache(maxsize=None)
    def regions(i,extras):
        return encode((cache[i,p] for p in sorted(touched[i]|extras)),segment.top)

    runs = {}
    archive,conditions = set(),[]
    history = []
    additional = set()
    while True:
        additions = defaultdict(set)
        for i,p in additional:
            additions[i].add(p)
        field = [regions(i,frozenset(additions[i])) for i in range(len(pool))]
        candidates = refits(field,segment.top)
        require(candidates[0].unresolved is None,"initial full optimizer must be settled")
        challenges=defaultdict(list)
        for i,entry in enumerate(candidates[1:]):
            if entry.unresolved is None:
                require(entry.loss==costs[i],"wrong settled value")
            else:
                challenges[entry.unresolved].append(i)
        history.append(dict(proposal=sorted(additional),challenges=sorted(challenges),
                            constraints=len(conditions)))
        if not challenges:
            return additional,history,candidates
        for xy in sorted(challenges):
            if xy not in runs:
                runs[xy] = [list(segment.play(task,*xy)) for task in pool]
                for i,seq in enumerate(runs[xy]):
                    for item in seq:
                        cache[i,item.path]=item
            for j in challenges[xy]:
                for n,row in necessary(runs[xy],initial,additional,j,costs[j]):
                    key=n,tuple(sorted(row.items()))
                    if key not in archive:
                        archive.add(key)
                        conditions.append((n,row))
        require(len(conditions)>history[-1]["constraints"],"no new constraint")
        additional = minimum_cover(conditions,preferred)


def run(root,inputs,out,timing):
    start = clock()
    full = read(root/"full/combined.json")
    log = read(root/"short/combined.json")
    prior,proposed = (Policy.load(full[t]) for t in ("start","end"))
    segment = Segment(prior,proposed)
    src = read(inputs)
    require([r["key"] for r in src]==full["source"],"case order")
    pool = [prepare(r) for r in src]
    initial,preferred = set(),set()
    for i,(entries,count) in enumerate(zip(log["traces"],log["first"],strict=True)):
        for j,z in enumerate(entries):
            (initial if j<count else preferred).add((i,tuple(map(int,z["path"]))))
    prepared = duration(start)
    costs = [t["loss"] for t in full["records"][1:]]
    chosen,steps,solved = solve(pool,initial,costs,segment,preferred)
    for f,b in zip(solved,full["records"],strict=True):
        require((f.loss,list(f.counts),list(f.chosen),f.omitted_loss)==
                (b["loss"],b["counts"],b["chosen"],b["omitted_loss"]),"incorrect final fit")
    report = dict(before=len(initial),trials=sum(len(t.log) for t in pool),
                  submissions=sum(t.submissions for t in pool),steps=steps,
                  additional=[dict(key=src[i]["key"],path="".join(map(str,q)),cost=pool[i].log[q].cost)
                              for i,q in sorted(chosen)])
    save(out,report)
    save(timing,dict(setup=prepared,total=duration(start)))
    print(report["trials"],"inspected",len(steps),"proposals",len(chosen),"retained",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results/influence"))
    parser.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--timing",type=Path,required=True)
    run(**vars(parser.parse_args()))
