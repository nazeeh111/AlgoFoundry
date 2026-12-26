"""Certify the selected facets for every compatible assignment of prices.

Uses only path names, the reference geometry, the proved projection and
proposed rules. The unknown integral prices can vary independently inside
their projected intervals. No disclosed price file or completed row is used.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
from math import ceil,floor,lcm
from pathlib import Path
import runpy

reader=runpy.run_path(str(Path(__file__).with_name("measurement_model.py")))
read,check,raw=(reader[n] for n in ("read","check","raw"))


def nearest(n,d):
    q,r=divmod(n,d)
    return q+int(2*r>d or 2*r==d and q%2==1)


def worst(a,b,side,u,lo,hi):
    """Exact minimum of alternative minus chosen slack, with attaining price."""
    if a==b:
        return 0,lo
    def delta(c):
        shift=side*c*u
        d=max(1,c)*u
        return nearest(10**6*(a+shift),d)-nearest(10**6*(b+shift),d)
    return min((delta(c),c) for c in range(lo,hi+1))


def context(task,path,rows):
    v,_=reader["fractions"](task,path)
    unit=lcm(*(x.denominator for x in v))
    x=tuple(int(t*unit) for t in v)
    scale=lcm(*(abs(row[-1]) for row in rows))
    u=unit*scale
    offsets=[sum(a*b for a,b in zip(r[:-1],x,strict=True))*(scale//abs(r[-1])) for r in rows]
    lo=ceil(F(-min(t for t,r in zip(offsets,rows,strict=True) if r[-1]>0),u))
    hi=floor(F(min(t for t,r in zip(offsets,rows,strict=True) if r[-1]<0),u))
    check(lo<=hi,"empty feasible interval")
    k=floor(task.opt+task.budget)
    hits=[t+u*(k if r[-1]>0 else -k-1)<0 for r,t in zip(rows,offsets,strict=True)]
    return offsets,hits,(u,lo,hi)


def certify(n,width,rows,offsets,hits,limits,model):
    winner=list(map(tuple,model["coefficients"]))
    check(len(winner)==len(set(winner))==2*width and all(r in rows for r in winner),"facet selection")
    check(model["target"]==100 and tuple(map(tuple,model["probes"]))==reader["sensors"],"measurement interface")
    def coverage(items):
        covered=0
        for i in items:
            covered|=hits[i]
        return covered
    def priority(indices):
        return (sum(x!=0 for i in indices for x in rows[i]),indices)
    both=[]
    for s in (1,-1):
        pool=tuple(i for i,r in enumerate(rows) if s*r[-1]>0)
        chosen=tuple(i for i in pool if rows[i] in winner)
        check(len(chosen)==width,"width")
        score=coverage(chosen).bit_count()
        offsets_chosen=[min(v[i] for i in chosen) for v in offsets]
        margins=[]
        cache={}
        def difference(j,i):
            a=offsets[j][i]
            b=offsets_chosen[j]
            if a==b:
                return 0
            if (j,i) not in cache:
                cache[j,i]=worst(a,b,s,*limits[j])[0]
            return cache[j,i]
        for g in combinations(pool,width):
            count=coverage(g).bit_count()
            check(count<=score,"coverage dominated")
            if count<score or g==chosen:
                continue
            margin=sum(difference(j,min(g,key=v.__getitem__)) for j,v in enumerate(offsets))
            # Round-off ties go to sparsity and then coefficient order.
            margins.append((margin,int(priority(g)<priority(chosen)),g))
        lower=min((d-e for d,e,_ in margins),default=None)
        cert=dict(side=s,hits=score,tied=len(margins)+1,slack_margin=min((d for d,e,g in margins),default=None),
                  after_ties=lower,certified=lower is None or lower>=0)
        if not cert["certified"]:
            d,e,rival=min(margins,key=lambda t:t[0]-t[1])
            prices=[worst(min(v[i] for i in rival),w,s,*args)[1]
                    for v,w,args in zip(offsets,offsets_chosen,limits,strict=True)]
            cert["witness"]=dict(chosen=chosen,rival=rival,slack_change=d,rival_wins_tie=bool(e),
                                 above_lower=[[i,c] for i,(c,z) in enumerate(zip(prices,limits,strict=True)) if c>z[1]])
        both.append(cert)
    known=0
    for j,r in enumerate(winner):
        best=min(winner[j:],key=lambda a:(-(known|hits[rows.index(a)]).bit_count(),a))
        check(r==best,"incorrect readout order")
        known|=hits[rows.index(r)]
    return dict(width=width,cases=n,remaining=n-known.bit_count(),sides=both)


def verify(root):
    menu=read(root/"screen/program.json")
    reader["analysis"]["check_program"](menu)
    rows=sorted(tuple(r["coefficients"]) for r in menu["relations"] if r["coefficients"][-1])
    batch=read(root/"measurement-model/batch.json")
    check(sha256(raw([[r["task"],r["geometry"]] for r in batch])).hexdigest()==reader["minimum"]["GEOMETRY"],
          "incorrect geometry")
    tasks={z["task"]:reader["Observed"](z["geometry"]) for z in batch}
    proposals=read(root/"unpriced/without-prices.json")
    schedule=read(root/"unpriced-sequence.json")
    check(len(proposals)==len(schedule)==5,"stage count")
    seen=set()
    offsets=[]
    hits=[0]*len(rows)
    limits=[]
    result=[]
    for j,(paths,models) in enumerate(zip(schedule,proposals,strict=True),1):
        for key,p in paths:
            check((key,p) not in seen,"repeated trial")
            seen.add((key,p))
            values,bits,args=context(tasks[key],tuple(map(int,p)),rows)
            for i,bit in enumerate(bits):
                if bit:
                    hits[i]|=1<<len(offsets)
            offsets.append(values)
            limits.append(args)
        check(len(offsets)==models["samples"],"history size")
        reports=[certify(len(offsets),k,rows,offsets,hits,limits,models["fits"][f"k{k}"]["weights"])
                 for k in range(1,4)]
        print("Stage",j,[(r["width"],[s["after_ties"] for s in r["sides"]]) for r in reports],flush=True)
        result.append(dict(stage=j,models=reports))
    check(len(seen)==2160 and not any(t.charge for t in tasks.values()),"record count")
    return dict(stages=result,unique_prices=sum(a==b for u,a,b in limits),
                largest_interval=max(b-a+1 for u,a,b in limits),
                price_choices=sum(b-a+1 for u,a,b in limits),
                certified=sum(all(x["certified"] for x in r["sides"]) for q in result for r in q["models"]))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results"))
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    report=verify(args.root)
    if args.out:
        with args.out.open("xb") as fh:
            fh.write(raw(report))
    print("Certified sparse fits",report["certified"],flush=True)
