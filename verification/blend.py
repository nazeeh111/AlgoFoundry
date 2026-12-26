"""Recover every training vector and verify the minimum size of a bound bank.

The independent code uses only the convexity proof, logged measurements,
and the model coefficients. It does not solve the training matrix games.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import combinations
from math import gcd,lcm
from pathlib import Path
import json
import runpy

reader=runpy.run_path(str(Path(__file__).with_name("measurement_model.py")))
read,check,raw=(reader[n] for n in ("read","check","raw"))
dot=reader["f"]["dot"]


def integers(vector):
    den=lcm(*(v.denominator for v in vector))
    a=[int(v*den) for v in vector]
    q=max(1,gcd(*a))
    return tuple(z//q for z in a)


def hit(sets):
    """Exact cardinality by dynamic programming over conflict masks."""
    all_rows=set().union(*sets)
    table={0:0}
    for j in sorted(all_rows):
        add=sum(1<<i for i,x in enumerate(sets) if j in x)
        for state,size in list(table.items()):
            v=state|add
            table[v]=min(size+1,table.get(v,len(sets)+1))
    return table[(1<<len(sets))-1]


def verify_model(spec,rows):
    check(spec["target"]==100 and tuple(map(tuple,spec["probes"]))==reader["sensors"],"probe interface")
    check(spec["coefficients"]==[list(r) for r in rows],"wrong signed filters")


def verify_side(values,actual,rows,s,proof,w):
    check(len(w)==len(rows) and all(type(x) is int and x>=0 for x in w)
          and gcd(*w)==1,"invalid mixture")
    combined=integers(tuple(sum(a*F(x,abs(t[-1])) for a,x,t in zip(w,col,rows,strict=True))
                        for col in zip(*rows,strict=True)))
    margins={}
    failed=set()
    for i,(z,c,k) in enumerate(zip(values,actual["prices"],actual["thresholds"],strict=True)):
        observed=(*z,c)
        check(dot(combined,observed)>=0,"incorrect bound")
        if (c>k)!=(s>0):
            continue
        edge=(*z,k+int(s<0))
        g=integers([-dot(r,edge)/abs(r[-1]) for r in rows])
        margins[i]=g
        if dot(w,g)<=0:
            failed.add(i)
    fixed=[i for i,g in margins.items() if max(g)<=0]
    contest={i for i,g in margins.items() if min(g)<=0<max(g)}
    check(proof["examples"]==len(margins) and proof["contested"]==len(contest)
          and proof["forced"]==fixed,"inconsistent input counts")
    check(proof["unresolved"]==len(failed) and sorted(failed-set(fixed))==proof["missed"],
          "inconsistent miss count")
    constraints=[]
    for conflict in proof["conflicts"]:
        subset={i for i,v in conflict}
        check(subset and len(subset)==len(conflict) and subset<=contest and
              all(type(i) is int and type(t) is int and t>0 for i,t in conflict),"invalid conflict")
        for j in range(len(rows)):
            check(sum(t*margins[i][j] for i,t in conflict)<=0,"a readout is not excluded")
        constraints.append(subset)
    q=hit(constraints)
    check(q+len(fixed)==len(failed),"conflicts do not certify optimum")
    return combined,dict(samples=len(margins),unavoidable=len(fixed),
            conflicts=len(constraints),excess=q,optimal_misses=len(failed))


def score_tables(values,actual,rows):
    # Each lower or upper facet is tight on some convex observation.
    # Store an integer bit mask of its correct decisions for this history.
    table={}
    for row in rows:
        a=row[-1]
        coverage=0
        regrets=[]
        for i,(z,c,k) in enumerate(zip(values,actual["prices"],actual["thresholds"],strict=True)):
            b=-dot(row[:-1],z)/a
            check(b<=c if a>0 else b>=c,"invalid bound on training vector")
            if (b>k if a>0 else b<k+1):
                coverage|=1<<i
            regrets.append(round(10**6*abs(b-c)/max(1,c)))
        table[row]=(coverage,regrets)
    return table


def sparse(table,width,report):
    selected=[]
    fits=[]
    for side in (1,-1):
        weights=[k for k in table if side*k[-1]>0]
        possible=[]
        for group in combinations(sorted(weights),width):
            union=0
            for row in group:
                union|=table[row][0]
            loss=sum(min(item) for item in zip(*(table[row][1] for row in group),strict=True))
            possible.append((-union.bit_count(),loss,sum(bool(x) for r in group for x in r),group))
        opt=min(possible)
        fits.append(dict(side=side,options=len(possible),hits=-opt[0],slack=opt[1],
                        tied=sum(t[0]==opt[0] for t in possible)))
        selected.extend(opt[-1])
    seen=0
    rows=[]
    progress=[]
    while selected:
        key=min(selected,key=lambda t:(-(seen|table[t][0]).bit_count(),t))
        selected.remove(key)
        rows.append(key)
        seen|=table[key][0]
        progress.append(seen.bit_count())
    verify_model(report["model"],rows)
    count=len(next(iter(table.values()))[1])
    misses=count-seen.bit_count()
    check(report["history"]==dict(covered=progress,unresolved=misses,samples=count,fit=fits,width=width),
          "sparse optimum or learning history")
    return misses


def run(root):
    program=read(root/"screen/program.json")
    reader["analysis"]["check_program"](program)
    candidates=sorted(tuple(r["coefficients"]) for r in program["relations"] if r["coefficients"][-1])
    tasks={}
    for row in read(root/"correction/references.json"):
        doc=row["proof"]
        t=reader["f"]["Restricted"](dict(geometry=doc,observed=[]))
        tasks[row["key"]]=t
    check(len(tasks)==639,"population")
    values=[]
    data=dict(prices=[],thresholds=[])
    reports=[]
    for j in range(1,6):
        events=read(root/f"correction/fits/continuous/stage-{j}.json")
        for turn in events["updates"]:
            for key,records in turn["new"].items():
                t=tasks[key]
                for row in records:
                    p=tuple(map(int,row["path"]))
                    check(p not in t.seen,"repeated label")
                    z,_=reader["fractions"](t,p)
                    cut=t.opt+t.budget
                    t.allowed[p]=row["cost"]<=cut
                    entry=t.trial(p)
                    check(entry["cost"]==row["cost"] and entry["coords"]==row["coords"],"wrong cost")
                    values.append(z)
                    data["prices"].append(entry["cost"])
                    data["thresholds"].append(cut.__floor__())
            check(turn["measure"]["measured"]==len(values),"missing history")
        combo=read(root/f"blend/stage-{j}.json")
        learned=[]
        tests=[]
        for s,proof,w in zip((1,-1),combo["results"],combo["model"]["weights"],strict=True):
            row,summary=verify_side(values,data,[r for r in candidates if s*r[-1]>0],s,proof,w)
            learned.append(row)
            tests.append(summary)
        verify_model(combo["model"],learned)
        table=score_tables(values,data,candidates)
        sparse_misses=[sparse(table,width,read(root/f"screen/fits/stage-{j}-k{width}.json"))
                     for width in (1,2,3)]
        q=sum(t["unavoidable"] for t in tests)
        # Each side with nonzero excess needs two or more bounds.
        # The two-per-side fit attains all individually possible labels.
        check(sparse_misses[1]==q,"four tests failed to attain the envelope")
        reports.append(dict(stage=j,examples=len(values),sparse=sparse_misses,mixture=tests,
                    unresolved=q,min_pair_misses=sum(t["optimal_misses"] for t in tests)))
        print(j,"checked",len(values),"trials",sparse_misses,flush=True)
    check(all(t["excess"]>0 for t in tests),"four-row lower bound failed")
    check(read(Path("model/screen.json"))==read(root/"screen/fits/stage-5-k2.json")["model"] and
          read(Path("model/blend.json"))==combo["model"],"wrong release")
    return dict(stages=reports,minimum_rows_at_final=4)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    doc=run(args.root)
    if args.out:
        with args.out.open("xb") as out:
            out.write(raw(doc))
