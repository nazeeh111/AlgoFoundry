"""Certify the full adaptive read minimum and forced threshold gaps.

For every proposed boundary, use a forward search on prefix sets to
prove one shared suffix order cannot cover the adjacent interval. This
reader never constructs the learner's deadline constraints or segments.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from fractions import Fraction as F
from bisect import bisect_left
from pathlib import Path
import runpy

m=runpy.run_path(str(Path(__file__).with_name("query_order.py")))
read,check,raw,D,ALL=(m[k] for k in ("read","check","raw","D","ALL"))


def floor(hits,seen):
    return min((len(h|seen) for h in hits),default=D)


def price(index,x,hits):
    q=next((i for i,cut in enumerate(index["cuts"]) if x[index["first"]]<=cut),len(index["cuts"]))
    pos={k:i for i,k in enumerate(index["orders"][q],1)}
    return min((max(pos[k] for k in h) for h in hits),default=D)


def impossible(items,first,target):
    """Upper limit target. Close paths only if no permutation can meet it."""
    n=len(items)
    layer={frozenset({first}):n}
    expanded=0
    for _ in range(1,D):
        new={}
        for seen,arrival in layer.items():
            expanded+=1
            live=[h for h in items if not any(s<=seen for s in h)]
            estimate=arrival+sum(floor(h,seen)-len(seen) for h in live)
            if estimate>target:
                continue
            if not live:
                return False,expanded
            v=arrival+len(live)
            for j in ALL-seen:
                key=seen|{j}
                new[key]=min(new.get(key,v),v)
        layer=new
        if not layer:
            break
    return not any(a<=target for a in layer.values()),expanded


def certify(rows,report):
    n=len(rows)
    check(all(all(len(s)>=2 for s in h) for _,h in rows),"single read proof")
    first=[sum(floor(h,{j}) for _,h in rows) for j in range(D)]
    check(report["first_lower"]==first and report["exact"],"first bound")
    plan=report["program"]
    i=plan["first"]
    check(i==report["first"] and type(i) is int and 0<=i<D,"first index")
    check(all(len(a)==D and a[0]==i and sorted(a)==list(range(D)) for a in plan["orders"]),"suffixes")
    check(sorted(set(plan["cuts"]))==plan["cuts"] and
          len(plan["cuts"])+1==len(plan["orders"])==len(report["ranges"]),"bad cut list")
    grouped=defaultdict(list)
    for j,(x,h) in enumerate(rows):
        grouped[x[i]].append(j)
    levels=sorted(grouped)
    check(len(levels)==report["distinct"],"wrong number of distinct readings")
    bounds=[]
    extra=[]
    for s in levels:
        ids=grouped[s]
        a=sum(floor(rows[t][1],{i}) for t in ids)
        b=min(sum(floor(rows[t][1],{i,j}) for t in ids) for j in ALL-{i})
        if b>a:
            extra.append(dict(value=s,one=a,minimum=b,indices=ids))
        bounds.append(b)
    value=sum(bounds)
    check(value==report["second_lower"] and report["extra"]==extra,"second bound")
    check(all(first[j]>value for j in ALL-{i}),"different first read possible")
    check(sum(price(plan,x,h) for x,h in rows)==value,"not attained")
    pos=forced=expanded=0
    for l,r in report["ranges"]:
        check(pos==l<r<=len(levels),"range continuity")
        if r<len(levels):
            check(levels[r-1]<=plan["cuts"][forced]<levels[r],"cut location")
            block=[rows[j][1] for z in levels[l:r+1] for j in grouped[z]]
            excluded,steps=impossible(block,i,sum(bounds[l:r+1]))
            check(excluded,"single suffix on a claimed necessary split")
            forced+=1
            expanded+=steps
        pos=r
    check(pos==len(levels) and forced==report["minimum_cuts"]==len(plan["cuts"]),"incorrect number of cuts")
    return dict(samples=n,first_values=len(levels),minimum=value,forced=forced,expanded=expanded,
                conflicts=len(extra),extra=value-first[i])


def shifts(program,train,test):
    """Range conditional on the fitted training partition and its suffixes.

    Reassign test-only first values within each legal threshold gap.
    Preserve ties as whole groups. A signed cost is additive over gaps.
    """
    j=program["first"]
    distinct=sorted({x[j] for x,h in train})
    cuts=program["cuts"]
    edges=[bisect_left(distinct,t+1) for t in cuts]
    check(all(0<k<len(distinct) for k in edges) and len(set(edges))==len(edges),"empty block")
    lo=[distinct[k-1] for k in edges]
    hi=[distinct[k]-1 for k in edges]
    P=lambda seq:dict(program,cuts=seq)
    for params in (P(lo),P(hi)):
        check(all(price(params,x,h)==price(program,x,h) for x,h in train),"changed training")
    base=0
    by_gap=defaultdict(Counter)
    for x,h in test:
        t=x[j]
        left=price(P(lo),x,h)
        right=price(P(hi),x,h)
        base+=left
        if left!=right:
            g=bisect_left(hi,t)
            check(g<len(edges) and lo[g]<t<=hi[g],"effect outside gap")
            by_gap[g][t]+=right-left
    low=high=base
    selected=[lo[:],lo[:]]
    for g,pairs in by_gap.items():
        costs=[(0,lo[g])]
        for t in sorted(pairs):
            costs.append((costs[-1][0]+pairs[t],t))
        a,b=min(costs),max(costs)
        low+=a[0]
        high+=b[0]
        selected[0][g],selected[1][g]=a[1],b[1]
    def total(thresholds):
        return sum(price(P(thresholds),x,h) for x,h in test)
    check([total(cuts) for cuts in selected]==[low,high],"invalid extremal gap choices")
    return dict(midpoint=total(cuts),all_low=base,all_high=total(hi),minimum=low,maximum=high,
                active_gaps=len(by_gap),argmin=selected[0],argmax=selected[1])


def matched(root,bank,one,two,plans):
    selected=(one-two,two-one)
    population=[{k for k,p in side} for side in selected]
    common=population[0]&population[1]
    names=["stage-5","balanced"]
    comparison={}
    for i,fit in enumerate(names):
        model=plans[fit]
        short=read(root/"read-order"/(fit+".json"))["adaptive"]
        def diff(group):
            counts=Counter()
            costs=Counter()
            for k,p in group:
                if k in common:
                    x,h=bank[k,p]
                    counts[k]+=1
                    costs[k]+=price(model,x,h)-m["play"](short,x,h)
            check(set(counts)==common,"task matching")
            scores=[F(costs[j],counts[j]) for j in sorted(common)]
            return dict(paths=sum(counts.values()),mean=str(sum(scores)/len(scores)),
                        losses=sum(v>0 for v in scores),wins=sum(v<0 for v in scores),
                        tied=scores.count(0),raw=sum(costs.values()))
        comparison[fit]=dict(in_sample=diff(selected[i]),cross=diff(selected[1-i]),
            locations=shifts(model,[bank[k] for k in (one,two)[i]],[bank[k] for k in selected[1-i]]))
    return dict(remaining=list(map(len,population)),shared_tasks=len(common),fits=comparison)


def audit(root,location):
    bank=m["bank"](root)
    a=read(root/"unpriced-sequence.json")
    b=read(root/"unpriced/balanced.json")["inputs"]
    data=[]
    plans={}
    tests={}
    for name,group in zip(m["NAMES"],[*a,b],strict=True):
        if name=="balanced":
            original,data=data,[]
        data.extend(bank[x,y] for x,y in group)
        r=read(location/(name+".json"))
        tests[name]=certify(data,r)
        plans[name]=r["program"]
        print(name,tests[name],flush=True)
    score={}
    for key,rows in (("original",original),("balanced",data)):
        score[key]={k:sum(price(w,x,hits) for x,hits in rows) for k,w in plans.items()}
    check(score==read(location/"scores.json"),"cross read counts")
    # Remove shared task/path pairs. The remaining task mix differs.
    # Evaluate the same tasks at equal weight as a separate diagnostic.
    one={tuple(t) for seq in a for t in seq}
    two=set(map(tuple,b))
    contrasts={}
    for k,keys in (("only_original",one-two),("only_balanced",two-one),("common",one&two)):
        costs={}
        for name in ("balanced","stage-5","stage-1"):
            short=read(root/"read-order"/(name+".json"))["adaptive"]
            costs[name]=dict(memory=sum(price(plans[name],*bank[j]) for j in keys),
                             single=sum(m["play"](short,*bank[j]) for j in keys))
        contrasts[k]=dict(paths=len(keys),costs=costs)
    return dict(audits=tests,disjoint=contrasts,matched=matched(root,bank,one,two,plans))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=Path("results"))
    cli.add_argument("--location",type=Path,default=Path("results/read-memory"))
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    report=audit(args.root,args.location)
    with args.out.open("xb") as output:
        output.write(raw(report))
