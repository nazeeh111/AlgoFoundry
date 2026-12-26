"""Compare group and individual cover using identical growing rival sets.

Use the same complete trajectory partition for both. No LP, mixed-integer
solve or previous compression solution determines the selection.
"""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

from algofoundry.closure import cover
from algofoundry.evidence import Compression,outcomes
from algofoundry.scan_search import read,save
from algofoundry.train_correction import clock,duration,prepare
from algofoundry.two_attempts import START,EXPLORE,Segment,require
from bench.minimum_log import describe


def convert(problem):
    atom=[frozenset([i]) for i in range(problem.n)]
    atom.extend(frozenset(map(int,pair)) for pair in problem.parent)
    tasks=[problem.labels[j][0] for j in problem.options]
    def expand(row):
        indices,demand=row
        parts=defaultdict(list)
        for index in indices:
            prefix=atom[index]
            parts[tasks[next(iter(prefix))]].append(prefix)
        return demand,dict(parts)
    return expand


def search(problem,limit):
    compile_one=convert(problem)
    history=[]
    timing=[]
    selected={"joint":set(),"individual":set()}
    initial=sorted(problem.required)
    indices=problem.options
    rows=[]
    keys=[]
    depth=defaultdict(int)
    while True:
        prev=problem.cuts
        start=clock()
        new={}
        counts={}
        for name,solution in selected.items():
            problem.cuts=dict(prev)
            vector=[int(i in solution) for i in range(problem.n)]
            counts[name]=problem.separate(vector,limit)
            for k,v in problem.cuts.items():
                if k not in prev:
                    new[k]=v
        problem.cuts=prev
        problem.cuts.update(new)
        info=dict(separate=duration(start))
        state=dict(against=counts,added=len(new))
        if not new:
            require(not any(counts.values()),"incomplete separation")
            timing.append(info)
            history.append(state)
            break
        for (ix,iy,omit),cut in new.items():
            row=compile_one(cut)
            keys.append((problem.x[ix],problem.y[iy],omit))
            for i,seq in row[1].items():
                depth[i]+=len(seq)
            rows.append(row)
        print("Rivals",len(keys),counts,"combined",len(new),flush=True)
        for name in selected:
            stamp=clock()
            solution,details=cover(rows,single=name=="individual")
            info[name]=duration(stamp)
            selected[name]=solution
            state[name]=dict(paid=len(solution),**details)
            print(name,len(solution),"steps",details["rounds"],"flows",details["flows"],
                  "cpu",round(info[name]["cpu"],3),flush=True)
        timing.append(info)
        history.append(state)
    final={name:sorted(set(initial)|{indices[i] for i in solution}) for name,solution in selected.items()}
    report=dict(mandatory=initial,optional=indices,depth=max(depth.values(),default=0),
                rivals=keys,history=history,selected=final)
    return report,timing


def run(inputs,out,timing,limit):
    out.mkdir(parents=True,exist_ok=False)
    t0=clock()
    data=read(inputs)
    segment=Segment(START,EXPLORE)
    tasks=[prepare(r) for r in data]
    records=[outcomes(segment,t) for t in tasks]
    cost=dict(preparation=duration(t0))
    mark=clock()
    problem=Compression(records,segment.top)
    cost["partition"]=duration(mark)
    print("Geometry",len(tasks),"reachable",len(problem.labels),"forced",len(problem.required),flush=True)
    mark=clock()
    report,runtime=search(problem,limit)
    cost["both"]=duration(mark)
    cost["rounds"]=runtime
    report.update(limit=limit,variables=problem.n,reachable=len(problem.labels),shape=problem.shape)
    for name,selected in report["selected"].items():
        keep=defaultdict(list)
        for index in selected:
            i,p,fail=problem.labels[index]
            keep[i].append(("".join(map(str,p)),not fail))
        chosen=[dict(task=r["key"],geometry=describe(r,t),observed=sorted(keep[i]))
                for i,(r,t) in enumerate(zip(data,tasks,strict=True))]
        save(out/(name+".json"),chosen)
        print(name,"retained",len(selected),flush=True)
    save(out/"history.json",report)
    save(timing,cost)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--limit",type=int,default=48)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
