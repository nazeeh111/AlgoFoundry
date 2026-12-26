"""Change as few prices as possible without changing any success bit.

Only the last six-facet model is under test. The other fitted subsets
admit independent price-invariance certificates. Candidate edits are
validated as explicit sums of absolute values before acceptance.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import combinations
from math import ceil,floor
from pathlib import Path

from algofoundry.completion import alternate
from algofoundry.convex import require
from algofoundry.screen import canonical,train,measure
from algofoundry.train_correction import clock,duration,prepare,read,save


def history():
    entries=[]
    for step in range(1,6):
        data=read(f"results/correction/fits/continuous/stage-{step}.json")
        for update in data["updates"]:
            for k,rows in update["new"].items():
                entries.extend((k,r["path"],r["cost"]) for r in rows)
    return entries


def gap(bound,cost):
    return round((bound-cost)*10**6/max(1,cost))


def attack():
    records=history()
    tasks={r["key"]:prepare(r) for r in read("results/correction-inputs.json")}
    rows=sorted(canonical())
    values=[]
    limits=[]
    upper=[i for i,r in enumerate(rows) if r[-1]<0]
    coverage={i:0 for i in upper}
    samples=[]
    possible=[]
    for j,(name,path,cost) in enumerate(records):
        t=tasks[name]
        x=measure(t,tuple(map(int,path)))
        samples.append((x,cost))
        bounds=[F(-sum(v*w for v,w in zip(x.values,r[:-1],strict=True)),r[-1]*x.unit) for r in rows]
        values.append(bounds)
        lo=ceil(max(b for i,b in enumerate(bounds) if i not in upper))
        hi=floor(min(bounds[i] for i in upper))
        if cost>x.limit:
            lo=max(lo,x.limit+1)
        else:
            hi=min(hi,x.limit)
        require(lo<=cost<=hi,"recorded price")
        limits.append((lo,hi))
        if lo!=hi:
            possible.append(j)
        for i in upper:
            if bounds[i]<x.limit+1:
                coverage[i]|=1<<j
    print("Flexible same-label prices",len(possible),flush=True)
    model,info=train(samples,3)
    require(model.export()==read_model(),"original model")
    chosen=tuple(i for i in upper if rows[i] in model.rows)
    def key(group):
        return sum(v!=0 for i in group for v in rows[i]),group
    def profile(group):
        return [min(v[i] for i in group) for v in values]
    original=profile(chosen)
    baseline=[gap(z,c) for z,(x,c) in zip(original,samples,strict=True)]
    best=None
    count=0
    for group in combinations(upper,3):
        if group==chosen:
            continue
        a,b,c=group
        if (coverage[a]|coverage[b]|coverage[c]).bit_count()!=info["fit"][1]["hits"]:
            continue
        count+=1
        rival=profile(group)
        need=sum(gap(t,c)-s for t,(x,c),s in zip(rival,samples,baseline,strict=True))
        target=need+int(key(chosen)<key(group))
        require(target>0,"wrong original winner")
        candidates=[]
        for q in possible:
            x,y=rival[q],original[q]
            if x==y:
                continue
            old=records[q][-1]
            value=gap(x,old)-gap(y,old)
            low,high=limits[q]
            gain,small,price=max((value-gap(x,v)+gap(y,v),-abs(old-v),v) for v in range(low,high+1))
            if gain>0:
                candidates.append((-gain,-small,q,price))
        if sum(-w for w,_,_,_ in candidates)<target:
            continue
        used=[]
        left=target
        for w,delta,q,price in sorted(candidates):
            used.append((q,price,-w))
            left+=w
            if left<=0:
                break
        candidate=len(used),group,need,used
        if best is None or candidate<best:
            best=candidate
    require(best is not None,"no possible attack")
    n,group,margin,selected=best
    print("Smallest shift",best,"rivals",count,flush=True)
    altered=list(samples)
    examples=[]
    for q,price,gain in selected:
        k,p,c=records[q]
        x=samples[q][0]
        t=tasks[k]
        z=alternate([F(v,x.unit) for v in x.values],price,t.opt.real*t.gain)
        examples.append(dict(index=q,key=k,path=p,old=c,new=price,reduction=gain,knots=z))
        altered[q]=(x,price)
    new,report=train(altered,3)
    require(set(new.rows)!=set(model.rows),"model unchanged")
    return dict(flexible=len(possible),rivals=count,chosen=chosen,competitor=group,margin=margin,
                edits=examples,min_edits=n,result=new.export(),history=report)


def read_model():
    from algofoundry.screen import Gate
    return Gate.load(read("results/screen/fits/stage-5-k3.json")["model"]).export()


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    args=p.parse_args()
    t=clock()
    answer=attack()
    save(args.out,answer)
    save(args.timing,duration(t))
