"""Independent lower bound on extra vectors after changing the cyclic reply.

The two prices are fixed. All possible additional measurements have
their physical values. No terminal price outside the original two is
read. The extra pass witnesses are independent convex completions.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import runpy

import numpy as np

r=runpy.run_path(str(Path(__file__).with_name("replies.py")))
check,read,m,f,raw=(r[k] for k in ("check","read","m","f","raw"))


def test_curve(knots,values,minimum,limit):
    check(len(knots)>0 and all(type(i) is int and F(v)>0 for i,v in knots),"invalid knots")
    def value(a):
        return sum(F(w)*abs(a-i) for i,w in knots)
    check(all(value(i)>=minimum for i,_ in knots),"response below real minimum")
    check(value(100).denominator==1 and value(100)<=limit,"price must be integral and pass")
    check(tuple((value(a)+value(b))/2 for a,b in m["sensors"])==values,"different measurements")


def known_cost(paths,log):
    cost=0
    for p in paths:
        if log.get(p,True):
            break
        cost+=1
    return cost


def certify(root,program,extra,doc):
    cases,base,rules=r["inputs"](root,program)
    proof=read(root/"proof.json")["direct"]
    replies={(q["task"],tuple(map(int,q["path"]))):
             q["price"] if q["task"].startswith("block") else q["alternative_cost"] for q in proof}
    check(len(replies)==2 and sum(map(len,base.values()))==1272,"wrong base")
    for (key,p),c in replies.items():
        check(base[key][p] is None,"undisputed price")
        base[key][p]=c<=cases[key].opt+cases[key].budget
    check(sum(replies.values())==14528+10007 and sorted(replies.values())==[10007,14528],
          "incorrect disclosed prices")
    for row in base.values():
        check(all(type(b) is bool for b in row.values()),"missing base outcome")

    extension=read(extra)
    upper={k:dict(v) for k,v in base.items()}
    r["apply"](cases,upper,extension,rules)
    fields=[]
    for key,t in cases.items():
        t.start.clear()
        t.seen.clear()
        for p,ok in upper[key].items():
            t.infer(p,ok)
        fields.append(list(f["helper"]["boxes"](t,t.start,f["A"],f["B"])))
    xs,ys,area,loss,known,sections=f["audit"]["dense"](fields)
    print("Independent upper field",loss.shape,flush=True)
    names=list(cases)
    outside={}
    for key,code,knots in doc["successful_curves"]:
        p=tuple(map(int,code))
        t=cases[key]
        check(p not in base[key] and (key,p) not in outside,"response reused")
        values=m["fractions"](t,p)[0]
        test_curve(knots,values,t.opt,t.opt+t.budget)
        outside[key,p]=True
    seen=set()
    counts=Counter()

    @lru_cache(maxsize=None)
    def admits_pass(k,p):
        if p in base[k]:
            return base[k][p]
        if (k,p) in outside:
            seen.add((k,p))
            return True
        t=cases[k]
        v=m["fractions"](t,p)[0]
        lo,hi=m["limits"](rules,v)
        b=hi<=t.opt+t.budget
        counts["bounded_pass" if b else "granted_failure"]+=1
        return b

    # For each nonwinner demand at least one unit above the true optimum.
    # Once capped at the deficit, the gain on a task is a sum of positive
    # conjunctions of the added labels. Their reward is bounded locally.
    terms=defaultdict(list)
    required=0
    rivals=[]
    for x,y,skip,w in doc["rivals"]:
        check(all(type(v) is int and 0<=v<=65535 for v in (x,y)) and
              type(w) is int and w>0 and skip in cases,"invalid rival")
        costs=loss.copy()
        for block in sections[names.index(skip)]:
            costs[block]-=1
        best=int(costs.min())
        check(int(known[costs==best].min())==len(cases),"uncertified minimum")
        i=int(np.searchsorted(xs,x,side="right"))-1
        j=int(np.searchsorted(ys,y,side="right"))-1
        check(costs[i,j]>best,"rival wins")
        paths={k:t.candidates(x,y) for k,t in cases.items() if k!=skip}
        original=sum(known_cost(v,base[k]) for k,v in paths.items())
        actual=sum(known_cost(v,upper[k]) for k,v in paths.items())
        check(costs[i,j]==actual,"rival price")
        deficit=best+1-original
        check(deficit>0,"useless rival")
        required+=w*deficit
        rivals.append([x,y,skip,w,best,original,actual,deficit])
        for k,seq in paths.items():
            missing=set()
            left=deficit
            for p in seq:
                if admits_pass(k,p):
                    break
                if p not in base[k]:
                    missing.add(p)
                if missing:
                    terms[k].append((frozenset(missing),w))
                    left-=1
                    if left==0:
                        break

    charge=doc["charge"]
    check(type(charge) is int and charge>0,"invalid price per label")
    peaks=[]
    for k,row in terms.items():
        best,n=m["minimum"]["max_surplus"](row,set(),charge)
        peaks.append([k,best,n])
    penalty=sum(p for k,p,n in peaks)
    minimum=(required-penalty+charge-1)//charge
    check(seen==set(outside),"unused completion")
    check(minimum==len(extension),"unmatched upper bound")
    total=sum(map(len,base.values()))
    return dict(disclosures=sorted(replies.values()),base=total,additional=minimum,
                total=total+minimum,charge=charge,weighted_demand=required,
                surplus=penalty,largest_task=max(n for k,p,n in peaks),
                alternatives=len(outside),potential_measurements=len(outside)+sum(counts.values()),
                counts=dict(counts),rivals=rivals)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results/measurement-model"))
    parser.add_argument("--program",type=Path,default=Path("results/screen/program.json"))
    parser.add_argument("--extra",type=Path,default=Path("results/augmentation/seven.json"))
    parser.add_argument("--proof",type=Path,default=Path("results/augmentation/lower.json"))
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=certify(args.root,args.program,args.extra,read(args.proof))
    print(result,flush=True)
    if args.out:
        with args.out.open("xb") as out:
            out.write(raw(result))
