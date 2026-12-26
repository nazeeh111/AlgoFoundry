"""Counterfactual prices in the fixed measurement batch.

Find every unresolved optimistic minimum after changing a disclosed
price while preserving all supplied averages. Additional observations
can be supplied in a separate batch. No undisclosed physical price or
trained filter is consulted.
"""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy
import numpy as np

m=runpy.run_path(str(Path(__file__).with_name("measurement_model.py")))
f=m["f"]
check,read,raw=(m[k] for k in ("check","read","raw"))


def inputs(root,program):
    docs=read(root/"batch.json")
    data=read(root/"proof.json")["direct"]
    check(sha256(raw([[r["task"],r["geometry"]] for r in docs])).hexdigest()==
          m["minimum"]["GEOMETRY"],"different measurement geometry")
    menu=read(program)
    m["analysis"]["check_program"](menu)
    rules=[r["coefficients"] for r in menu["relations"]]
    cases={}
    paths={}
    disputed={(r["task"],r["path"]):r for r in data}
    for row in docs:
        key=row["task"]
        t=m["Observed"](row["geometry"])
        check(t.opt.__ceil__()<=(t.opt+t.budget).__floor__(),"no compatible passing constant")
        cases[key]=t
        paths[key]={}
        for code in row["paths"]:
            p=tuple(map(int,code))
            values,_=m["fractions"](t,p)
            low,high=m["limits"](rules,values)
            threshold=t.opt+t.budget
            if low<=threshold<high:
                d=disputed[key,code]
                t.disclose(p,d["price"])
                m["conflict"](d,values,t.opt,threshold,None)
                decision=None
            else:
                decision=high<=threshold
            check(p not in paths[key],"duplicate path")
            paths[key][p]=decision
    return cases,paths,rules


def apply(cases,paths,extra,rules):
    for key,code in extra:
        t=cases[key]
        p=tuple(map(int,code))
        check(p not in paths[key],"duplicate measurement vector")
        lo,hi=m["limits"](rules,m["fractions"](t,p)[0])
        limit=t.opt+t.budget
        paths[key][p]=None if lo<=limit<hi else hi<=limit


def scan(groups,names,probe=False):
    xs,ys,area,loss,known,sections=f["audit"]["dense"](groups)
    bad=0
    summary=[]
    at=None
    actual=None
    for j in range(len(names)+1):
        D=loss.copy()
        if j:
            for block in sections[j-1]:
                D[block]-=1
        minimum=int(D.min())
        mask=D==minimum
        num=int(area[mask].sum())
        count=int(known[mask].min())
        if count<len(names):
            bad+=int(j>0)
        if j==0:
            actual=[minimum,num,count]
        elif probe and names[j-1]=="0-001":
            u=int(np.searchsorted(xs,10967,side="right"))-1
            at=dict(omit="0-001",x=10967,y=0,best=minimum,loss=int(D[u,0]),
                    known=int(known[u,0]))
        summary.append((minimum,num,count))
    return dict(missing_deletions=bad,full=actual,
        digest=sha256(raw([v[:2] for v in summary])).hexdigest(),probe=at)


def run(root,program,more=None):
    cases,paths,rules=inputs(root,program)
    out={}
    for name,items in [("fixed",[])]+([] if more is None else [("additional",read(more))]):
        apply(cases,paths,items,rules)
        labels=[(k,p) for k,g in paths.items() for p,ok in g.items() if ok is None]
        check(len(labels)<=8,"unexpectedly large test")
        variables={k for k,p in labels}
        groups={}
        records=[]
        for values in product((True,False),repeat=len(labels)):
            truth=dict(zip(labels,values,strict=True))
            for key,t in cases.items():
                if key not in variables and key in groups:
                    continue
                t.start.clear()
                t.seen.clear()
                for p,v in paths[key].items():
                    t.infer(p,v if v is not None else truth[key,p])
                groups[key]=list(f["helper"]["boxes"](t,t.start,f["A"],f["B"]))
            report=scan(list(groups.values()),list(groups),name=="fixed")
            print(name,values,report,flush=True)
            if more and name=="additional":
                check(not report["missing_deletions"] and report["full"][2]==len(cases),
                      "unsettled reply under extended batch")
            records.append(dict(success=values,**report))
        out[name]=dict(vectors=sum(map(len,paths.values())),
                       uncertain=[(k,"".join(map(str,p))) for k,p in labels],outcomes=records)
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/measurement-model"))
    p.add_argument("--program",type=Path,default=Path("results/screen/program.json"))
    p.add_argument("--more",type=Path)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    d=run(args.root,args.program,args.more)
    if args.out:
        with args.out.open("xb") as out:
            out.write(raw(d))
