"""Classify every individually indispensable outcome by single erasure.

This is a separate audit using the full reachable table. Minimality of
the smaller log has a much cheaper proof in minimum_log.py.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np

basis=runpy.run_path(str(Path(__file__).with_name("minimum_log.py")))
f,raw=basis["FIVE"],basis["raw"]
check=f["check"]
boxes=f["helper"]["boxes"]


def erase_costs(case,paths,x,y):
    cost=np.zeros(len(x),np.int8)
    known=np.zeros_like(cost)
    for a,b,c,d,z,k in boxes(case,paths,f["A"],f["B"]):
        mask=(a<=x)&(x<=b)&(c<=y)&(y<=d)
        if z:
            cost[mask]+=z
        if k:
            known[mask]+=k
    return cost,known


def run(root):
    spec=json.loads((root/"retained.json").read_bytes())
    geometry=[[r["task"],r["geometry"]] for r in spec]
    check(sha256(raw(geometry)).hexdigest()==basis["GEOMETRY"],"different inputs")
    rows=json.loads((root/"measured.json").read_bytes())
    groups=[]
    cases=[]
    for record,source in zip(rows,spec,strict=True):
        check(record["key"]==source["task"],"source order")
        task=f["Restricted"](dict(geometry=source["geometry"],observed=[]))
        for code,price in record["trials"]:
            p=tuple(map(int,code))
            check(p not in task.allowed,"duplicate price")
            task.allowed[p]=price<=task.opt+task.budget
            check(task.trial(p)["cost"]==price,"wrong price")
        groups.append(list(boxes(task,task.allowed,f["A"],f["B"])))
        cases.append(task)
    xs,ys,_,D,C,_=f["audit"]["dense"](groups)
    check(int(C.min())==int(C.max())==len(rows),"incomplete forward table")
    base=int(D.min())
    # A deletion saves at most two failures, and an erasure saves at
    # most two more. Witnesses beyond base+4 are therefore impossible.
    I,J=np.nonzero(D<=base+4)
    x=np.asarray(xs)[I]
    y=np.asarray(ys)[J]
    total=D[I,J]
    own=np.empty((len(rows),len(I)),np.int8)
    for j,t in enumerate(cases):
        own[j],known=erase_costs(t,t.allowed,x,y)
        check(known.min()==1 and known.max()==1,"unsettled trajectory")
    check(np.array_equal(total,own.sum(axis=0)),"wrong total")
    # The two smallest slacks allow a constant-time query excluding
    # a specified deletion. Include the undeleted fit in every query.
    slacks=total[None,:]-own
    slacks-=slacks.min(axis=1)[:,None]
    slacks=np.vstack((slacks,total-base)).astype(np.int8)
    first=slacks.argmin(axis=0)
    small,second=np.partition(slacks,1,axis=0)[:2]
    winners=small==0
    need=[]
    adverse=[]
    for j,(case,row) in enumerate(zip(cases,rows,strict=True)):
        protected=np.where(first==j,second,small)
        initial=set(case.allowed)
        for path in sorted(initial):
            alt,k=erase_costs(case,initial-{path},x,y)
            lost=own[j]-alt
            check((lost>=0).all() and (lost<=2).all(),"erasure increases a loss")
            label=[row["key"],"".join(map(str,path))]
            if (k[winners]==0).any():
                need.append(label)
                continue
            effective=(~winners)&(lost>=protected)
            if effective.any():
                t=int(effective.argmax())
                skip=int(np.argmin(np.where(np.arange(len(rows)+1)==j,100,slacks[:,t])))
                check(skip!=j and int(slacks[skip,t])==int(protected[t]),"wrong omission")
                adverse.append(dict(task=label[0],path=label[1],x=int(x[t]),y=int(y[t]),
                    excluded=None if skip==len(rows) else rows[skip]["key"],
                    gap=int(protected[t]),reduction=int(lost[t])))
    tests=sum(len(c.seen) for c in cases)
    return dict(labels=tests,shape=D.shape,near=len(I),winner_cells=int(winners.sum()),full=base,
                on_winners=len(need),digest=sha256(raw(need)).hexdigest(),others=adverse,
                necessary=len(need)+len(adverse),dispensable=tests-len(need)-len(adverse))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/minimum-log"))
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    report=run(args.root)
    if args.out:
        with args.out.open("xb") as fp:
            fp.write(raw(report))
    print({k:v for k,v in report.items() if k!="others"})
