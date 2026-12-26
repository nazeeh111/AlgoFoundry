"""Check a minimum log for the full fit and every one-case omission.

The upper certificate works alone. The lower certificate supplies
additional successful experiments and weighted rival policies. All
unmentioned labels are treated as freely variable. No learning, search
or mathematical optimization package is called.
"""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np

FIVE=runpy.run_path(str(Path(__file__).with_name("five.py")))
check=FIVE["check"]
A,B=FIVE["A"],FIVE["B"]
GEOMETRY="b5ac62efd9c2561b5e92d50dd43bc87de70f41a98f21505bc8dd2250220c2a8c"


def raw(value):
    return (json.dumps(value,separators=(",",":"),sort_keys=True)+"\n").encode()


def load(path):
    records=json.loads(path.read_bytes())
    geometry=[[r["task"],r["geometry"]] for r in records]
    check(sha256(raw(geometry)).hexdigest()==GEOMETRY,"wrong inputs or order")
    check(len(set(row[0] for row in geometry))==len(records)==639,"task list")
    cases={}
    groups=[]
    for row in records:
        check(set(row)=={"task","geometry","observed"},"unexpected fields")
        t=FIVE["Restricted"](row)
        for p in t.start:
            t.trial(p)
        groups.append(list(FIVE["helper"]["boxes"](t,t.start,A,B)))
        t.sealed=True
        cases[row["task"]]=t
    return cases,groups


def certify(cases,groups):
    xs,ys,width,loss,known,sections=FIVE["audit"]["dense"](groups)
    different=np.zeros(loss.shape,bool)
    optimum={}
    for j,key in enumerate([None,*cases]):
        cost=loss.copy()
        if j:
            for block in sections[j-1]:
                cost[block]-=1
        best=int(cost.min())
        chosen=(cost==best)
        check(known[chosen].min()==len(cases),"an optimistic winner is unresolved")
        different|=chosen
        optimum[key]=(best,int(width[chosen].sum()))
    # A winning trajectory determines each of its labels. Even a trial
    # on the omitted task must be fixed to certify its replay.
    required={k:set() for k in cases}
    wins=[]
    for u,v in zip(*np.nonzero(different)):
        x,y=xs[u],ys[v]
        before=sum(map(len,required.values()))
        for k,t in cases.items():
            p,q=t.candidates(x,y)
            check(p in t.start,"unknown first trial")
            required[k].add(p)
            if not t.start[p]:
                check(q in t.start,"unknown retry")
                required[k].add(q)
        increase=sum(map(len,required.values()))-before
        if increase:
            wins.append([x,y,increase])
    retained=sum(len(t.seen) for t in cases.values())
    required_count=sum(map(len,required.values()))
    summary=dict(fits=len(optimum),labels=retained,full=optimum[None],partition=loss.shape,
                 winning_cells=int(different.sum()),winning_pairs=int(width[different].sum()),
                 on_winners=required_count,newly_required=wins,
                 optimal_values=sorted(Counter(v[0] for k,v in optimum.items() if k is not None).items()),
                 fit_digest=sha256(raw(list(optimum.values()))).hexdigest())
    def winner(x,y):
        return different[bisect_right(xs,x)-1,bisect_right(ys,y)-1]
    return summary,required,optimum,winner


def max_surplus(terms,on_winners,price):
    """Enumerate every subset of this task's labels outside the winning trajectories.

    A term contributes its weight only if all its paths are disclosed.
    The exact certificate bound below is small enough for direct summation.
    """
    paths=sorted(set().union(*(term for term,w in terms))-on_winners)
    check(len(paths)<=20,"verification domain exceeds the small-instance limit")
    index={p:1<<j for j,p in enumerate(paths)}
    points=Counter()
    for term,w in terms:
        points[sum(index[p] for p in set(term)-on_winners)]+=w
    peak=max(sum(w for m,w in points.items() if s&m==m)-price*s.bit_count()
             for s in range(1<<len(paths)))
    return peak,len(paths)


def lower_bound(data,cases,required,optimum,winner):
    price=data["capacity"]
    rows=data["multipliers"]
    check(type(price) is int and price>0 and rows,"invalid price or multipliers")
    demand=0
    for x,y,k,w in rows:
        check(all(type(v) is int and 0<=v<=FIVE["TOP"] for v in (x,y)) and
              k in cases and type(w) is int and w>0,"invalid rival")
        # A strict loss on every deletion is stronger than necessary here.
        check(not winner(x,y),"rival is an optimizer")
        demand+=w*(optimum[k][0]+1)
    # Do not read another label until the upper proof has succeeded.
    for k,code in data["success"]:
        p=tuple(map(int,code))
        t=cases[k]
        check(p not in t.allowed,"repeated success")
        t.allowed[p]=True
        t.sealed=False
        t.trial(p)
        t.sealed=True
    surplus=0
    sizes=Counter()
    for key,t in cases.items():
        terms=[]
        for x,y,k,w in rows:
            if key==k:
                continue
            p,q=t.candidates(x,y)
            if t.allowed.get(p) is True:
                continue
            terms.append(((p,),w))
            if t.allowed.get(q) is not True:
                terms.append(((p,q),w))
        value,n=max_surplus(terms,required[key],price)
        sizes[n]+=1
        surplus+=value
    debt=demand-surplus
    extra=max(0,(debt+price-1)//price)
    return dict(price=price,rivals=len(rows),demand=demand,surplus=surplus,
                additional_needed=extra,unpaid=debt,groups=sorted(sizes.items()),
                audit_successes=len(data["success"]))


def verify(retained,lower=None):
    cases,groups=load(retained)
    report,required,values,winner=certify(cases,groups)
    if lower is not None:
        added=lower_bound(json.loads(lower.read_bytes()),cases,required,values,winner)
        limit=added["additional_needed"]+report["on_winners"]
        check(limit==report["labels"],"no matching lower bound")
        report.update(lower=added,minimum=limit)
    report["priced"]=sum(len(t.seen) for t in cases.values())
    report["prefixes"]=sum(len(t.features) for t in cases.values())
    return report


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    root=Path("results/minimum-log")
    p.add_argument("--retained",type=Path,default=root/"retained.json")
    p.add_argument("--lower",type=Path,default=root/"audit-labels.json")
    p.add_argument("--upper-only",action="store_true")
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    report=verify(args.retained,None if args.upper_only else args.lower)
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw(report))
    print(raw(report).decode().strip())
