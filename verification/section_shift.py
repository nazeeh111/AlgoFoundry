"""Post hoc interventions on the final and intermediate search policies.

Hold the geometry, branch budget, continuation and labels fixed. Restore
one earlier decision at a time, then recompute the rest of the solve.
This analysis reuses observed outcomes and cannot select a new checkpoint.
"""
from pathlib import Path
from collections import Counter
import argparse
import numpy as np

from algofoundry.scan_search import read,save
from algofoundry.scan import check
from algofoundry.signal import geometry,Spec
from algofoundry.section_model import Rule,scaled,evaluate
from algofoundry.slice_data import describe
from algofoundry.section_trial import solve

PAIR=("learn-512-101","learn-768-101")


class Swap:
    def __init__(self,target,other,replace=None):
        self.target=target
        self.other=other
        self.replace=replace
        self.seen=0
        self.differences=[]

    def __call__(self,points,axes,gain):
        index=self.seen
        self.seen+=1
        x=scaled(describe(points,axes,gain))
        scores=[np.rint(evaluate(rule.w,x)[0]*1.e7).astype(int).tolist()
                for rule in (self.target,self.other)]
        t,p=[int(np.argmax(z)) for z in scores]
        if t!=p:
            self.differences.append(dict(index=index,gain=gain,axes=[a.index for a in axes],
                    target=axes[t].index,other=axes[p].index,scores=scores))
        return axes[p if self.replace==index else t]


def contrast(case,geo,target,other,name):
    plain=Swap(target,other)
    ref=case["methods"][name]
    check(solve(geo,plain)==ref,"archived path drift")
    records=[]
    for decision in plain.differences:
        policy=Swap(target,other,decision["index"])
        out=solve(geo,policy)
        check(decision in policy.differences,"pre-intervention path changed")
        if out["result"] is not None:
            check(out["result"]["bits"]==case["bits"],"different answer")
        records.append(dict(**decision,swapped=out["expense"],status=out["status"],
                            delta=out["expense"]-ref["expense"]))
    return dict(actions=plain.seen,work=ref["expense"],changes=records)


def run(out):
    folder=Path("results/section-panel")
    train=read("results/section-fit/learn-101.json")["checkpoints"]
    early,final=map(lambda t:Rule(train[t]),("512","768"))
    info=read(folder/"inputs.json")
    report={}
    for family in ("forecast","block"):
        rows={}
        counts=Counter()
        for name in info["cases"]:
            if not name.startswith(family+"-"):
                continue
            record=read(folder/(name+".json"))
            spec=Spec(**{k:tuple(v) if isinstance(v,list) else v for k,v in record["spec"].items()})
            geo=geometry(spec)
            a=contrast(record,geo,early,final,PAIR[0])
            b=contrast(record,geo,final,early,PAIR[1])
            delta=b["work"]-a["work"]
            rows[name]=dict(middle=a,final=b,delta=delta)
            counts.update(delta=delta,actions=b["actions"],changes=len(b["changes"]),
                          cases=int(bool(b["changes"])),work_changed=int(delta!=0))
        report[family]=dict(rows=rows,totals=dict(counts))
        print(family,dict(counts),flush=True)
        for case,data in rows.items():
            if abs(data["delta"])<10:
                continue
            print(case,data["delta"],[(c["index"],c["gain"],c["target"],c["other"],c["delta"])
                    for c in data["final"]["changes"] if c["delta"]],flush=True)
    save(out,report)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("results/section-shift.json"))
    run(parser.parse_args().out)
