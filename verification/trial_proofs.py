"""Independent verification of the minimum experiment certificates.

Reconstruct each price. Verify each lower-bound witness under the
most favorable completion outside its proposed obstruction. Use a
binary include/exclude recurrence for the transversal lower bound.
"""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from math import isfinite
from pathlib import Path
import runpy

v=runpy.run_path(str(Path(__file__).with_name("center_fit.py")))
check,read,token,raw=(v[k] for k in ("check","read","token","raw"))
FAMILIES=("heat","aperture","wave","fringe")


def inputs(root):
    audit=read(root/"check.json")
    rows=read(root/"traces.json")
    check(token(rows)==audit["traces"],"source rows")
    prices=[v["measure"](r,*v["c"]["proof"](r["key"])) for r in rows]
    check(token(prices)==audit["price_table"],"source prices")
    labels=[[price>r["limit"] for price in table] for table,r in zip(prices,rows,strict=True)]
    return rows,labels


def partition(rows,salt,families):
    layout={}
    for i,r in enumerate(rows):
        stem,profile=r["key"].rsplit("-",1)
        layout.setdefault(stem,{})[profile]=i
    groups=[]
    for family in families:
        batch=[]
        for _,stem in sorted((sha256((salt+"/"+name).encode()).hexdigest(),name)
                              for name in layout if name.startswith(family+"-")):
            batch.extend(layout[stem][p] for p in ("uniform","unequal","shift"))
            if len(batch)==12:
                groups.append(batch)
                batch=[]
        check(not batch,"incomplete episode")
    check(sorted(j for u in groups for j in u)==list(range(len(rows))),"nonpartition")
    return groups


def transversals(edges):
    """Split on whether a maximum-degree element belongs to the solution."""
    keys=sorted(set().union(*edges))
    address={u:1<<n for n,u in enumerate(keys)}
    @lru_cache(None)
    def visit(masks):
        if not masks:
            return 0
        union=0
        packing=0
        forced=0
        degree={}
        for m in masks:
            check(m>0,"empty obstruction")
            if not m&union:
                packing+=1
                union|=m
            if not m&(m-1):
                forced|=m
            while m:
                b=m&-m
                degree[b]=degree.get(b,0)+1
                m-=b
        if forced:
            rest=tuple(m for m in masks if not m&forced)
            return forced.bit_count()+visit(rest)
        choice=max(degree,key=lambda b:(degree[b],b))
        include=1+visit(tuple(m for m in masks if not m&choice))
        if include==packing:
            return include
        exclude=visit(tidy({m&~choice for m in masks}))
        return min(include,exclude)
    def tidy(masks):
        smallest=[]
        for m in sorted(masks,key=lambda u:(u.bit_count(),u)):
            if all(other&m!=other for other in smallest):
                smallest.append(m)
        return tuple(smallest)
    return visit(tidy({sum(address[u] for u in edge) for edge in edges}))


def rank(rows,model):
    check(set(model)=={"feature","unit","low","high","threshold"},"invalid model")
    name=model["feature"]
    t=model["threshold"]
    unit=rows[0]["unit"]
    check(model["unit"]==unit,"resolution")
    def action(side):
        kind,tick=model[side]
        check(type(tick) is int and 0<=tick<=2*unit and kind in v["CHARTS"],"action")
        return abs(tick-unit),v["CHARTS"].index(kind),tick
    left,right=action("low"),action("high")
    if name is None:
        check(t is None and left==right,"misreported constant")
        return (-1,left)
    check(name in v["SENSORS"] and type(t) is int,"split field")
    x=sorted(r["features"][name] for r in rows)
    k=sum(i<=t for i in x)
    check(0<k<len(rows) and t==(x[k]+x[k-1])//2,"split midpoint")
    return (abs(len(rows)-2*k),v["SENSORS"].index(name),k,left,right)


def terminal(rows,model,failed):
    paid=set()
    correct=set()
    for i,r in enumerate(rows):
        for j in v["choose"](r,r["features"],model):
            if (i,j) in failed:
                paid.add((i,j))
            else:
                correct.add((i,j))
                break
    return paid,correct


def certify(rows,labels,doc):
    def claimed(vals):
        letters=set()
        for i,j in vals:
            check(type(i) is type(j) is int and (i,j) not in letters,"experiment identity")
            letters.add((i,j))
        return letters
    def solve(failed):
        known=[{} for r in rows]
        for i,j in failed:
            known[i][j]=True
        best=v["cheapest"](rows,[r["features"] for r in rows],known,"conditional",rows[0]["unit"])
        return best["floor"],best["weights"]
    bad={(i,j) for i,table in enumerate(labels) for j,b in enumerate(table) if b}
    optimum,model=solve(bad)
    goal=optimum,rank(rows,model)
    required,positive=terminal(rows,model,bad)
    chosen=claimed(doc["failures"])
    check(required<=chosen<=bad and claimed(doc["successes"])==positive,"missing necessary query")
    check(solve(chosen)==(optimum,model),"inadequate upper bound")
    check(doc["minimum"]==len(chosen)+len(positive),"price")
    clauses=[]
    for entry in doc["cuts"]:
        alternative=entry["guide"]
        forbidden=claimed(entry["cut"])
        check(forbidden and forbidden<=bad-required,"invalid obstruction")
        loss=len(terminal(rows,alternative,bad-forbidden)[0])
        check((loss,rank(rows,alternative))<goal,"no counterexample at maximal disclosure")
        clauses.append(forbidden)
    number=transversals(clauses)
    check(len(required)+number==len(chosen),"optimality gap")
    # A static hindsight ordering suffices even under the online rule
    # that forbids experiments off the current optimistic winner.
    seen=set()
    trace=[]
    while seen!=chosen:
        _,proposed=solve(seen)
        _,pending=terminal(rows,proposed,seen)
        choices=pending&chosen
        check(choices,"minimum certificate cannot be realized by a static order")
        key=min(choices)
        seen.add(key)
        trace.append(key)
    trace.extend(sorted(positive))
    check(len(trace)==doc["minimum"],"realized price")
    return dict(queries=doc["minimum"],order=trace,first_or_retry=len(required)+len(positive),
                additional=number,cuts=len(clauses),loss=optimum,model=model)


def validate_time(d):
    check(set(d)=={"wall","cpu"} and all(isfinite(k) and k>=0 for k in d.values()),"time")


def audit(rows,labels,ids,doc,timing):
    check(token(rows)==doc["source"] and token(labels)==doc["responses"],"price provenance")
    check(token(doc)==timing["source"],"receipt")
    findings=[]
    for g,p,t in zip(ids,doc["proofs"],timing["episodes"],strict=True):
        validate_time(t)
        check(g==p["group"],"group mismatch")
        result=certify([rows[j] for j in g],[labels[j] for j in g],p)
        findings.append(result)
    return dict(source=token(doc),episodes=findings,total=sum(x["queries"] for x in findings),
                additional=sum(x["additional"] for x in findings),
                cuts=sum(x["cuts"] for x in findings))


def run(root,source,timing,out):
    rows,labels=inputs(root)
    groups=partition(rows,"cost0",FAMILIES)
    time=read(timing)
    validate_time(time["prepare"])
    result=audit(rows,labels,groups,read(source),time)
    print({k:x for k,x in result.items() if k!="episodes"})
    with out.open("xb") as f:
        f.write(raw(result))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    for name in ("source","timing","out"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
