"""Can the six-rule fit change without changing a single observed success?

Inspect every coverage-tied competitor on both sides. Reconstruct the
actual prices, certify the number of edits needed to beat the recorded
tie-breaker, and check every replacement curve independently.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import runpy

here=Path(__file__).parent
v=runpy.run_path(str(here/"price_invariance.py"))
m=v["reader"]
read,check,raw=(v[k] for k in ("read","check","raw"))


def alternatives(root):
    with_edits=read(root/"price-shift.json")
    patch={r["index"]:r for r in with_edits["edits"]}
    check(len(patch)==len(with_edits["edits"])==with_edits["min_edits"],"repeated edit")
    menu=read(root/"screen/program.json")
    m["analysis"]["check_program"](menu)
    rows=sorted(tuple(r["coefficients"]) for r in menu["relations"] if r["coefficients"][-1])
    sources=read(root/"measurement-model/batch.json")
    cases={r["task"]:m["Observed"](r["geometry"]) for r in sources}
    model=read(root/"screen/fits/stage-5-k3.json")["model"]
    seen=[]
    for j in range(1,6):
        data=read(root/f"correction/fits/continuous/stage-{j}.json")
        for step in data["updates"]:
            seen.extend((k,r["path"],r["cost"]) for k,g in step["new"].items() for r in g)
    check(len(seen)==2160 and [(k,p) for k,p,c in seen]==[
        tuple(r) for stage in read(root/"unpriced-sequence.json") for r in stage],"schedule")
    filled=[]
    hits=[0]*len(rows)
    changed=[]
    for j,(key,code,c) in enumerate(seen):
        t=cases[key]
        p=tuple(map(int,code))
        offset,flags,(u,lo,hi)=v["context"](t,p,rows)
        t.disclose(p,c)
        K=(t.opt+t.budget).__floor__()
        if c<=K:
            hi=min(hi,K)
        else:
            lo=max(lo,K+1)
        check(lo<=c<=hi,"invalid recorded outcome")
        d=c
        if j in patch:
            row=patch[j]
            d=row["new"]
            check((key,code,c)==(row["key"],row["path"],row["old"]) and
                  type(d) is int and lo<=d<=hi and d!=c,"invalid price edit")
            knots=row["knots"]
            check(knots and all(type(k) is int and F(w)>0 for k,w in knots),"not a positive curve")
            def value(x):
                return sum(F(w)*abs(x-k) for k,w in knots)
            check(min(value(k) for k,w in knots)>=t.opt,"infeasible lower bound")
            check(value(100)==d,"wrong price")
            series=m["fractions"](t,p)[0]
            check(all(value(a)+value(b)==2*z for (a,b),z in zip(m["sensors"],series,strict=True)),
                  "measurement changed")
            changed.append((j,key,code,c,d,K))
        filled.append((offset,u,lo,hi,c,d))
        for r,flag in enumerate(flags):
            if flag:
                hits[r]|=1<<j
    check(len(changed)==len(patch),"missing edits")
    print("Checked",len(seen),"original prices and",len(patch),"alternative curves",flush=True)
    def key(g):
        return sum(bool(x) for i in g for x in rows[i]),g
    def union(g):
        mask=0
        for j in g:
            mask|=hits[j]
        return mask
    def penalties(i,a,b,s,c):
        vals,u,*_=filled[i]
        def slack(x):
            return round(F((x+s*c*u)*10**6,u*max(1,c)))
        return slack(a)-slack(b)
    def win_count(s):
        valid=tuple(i for i,r in enumerate(rows) if s*r[-1]>0)
        best=tuple(i for i in valid if list(rows[i]) in model["coefficients"])
        check(len(best)==3,"expected three tests")
        baseline=[min(x[i] for i in best) for x,*_ in filled]
        options=[]
        all_counts=[]
        minimum=[]
        for g in combinations(valid,3):
            if union(g).bit_count()!=union(best).bit_count():
                check(union(g).bit_count()<union(best).bit_count(),"better coverage exists")
                continue
            profile=[min(x[i] for i in g) for x,*_ in filled]
            before=after=0
            benefits=[]
            for j,((_,u,lo,hi,c,d),a,b) in enumerate(zip(filled,profile,baseline,strict=True)):
                if a==b:
                    continue
                z=penalties(j,a,b,s,c)
                before+=z
                after+=penalties(j,a,b,s,d)
                if lo<hi:
                    value=min(penalties(j,a,b,s,t) for t in range(lo,hi+1))
                    benefits.append(z-value)
            all_counts.append((before,*key(g)))
            options.append((after,*key(g)))
            if g!=best:
                # A change on k observations cannot improve the margin by
                # more than the k largest separate improvements, in any order.
                for k,z in enumerate(sorted(benefits,reverse=True),1):
                    before-=z
                    if before<0 or before==0 and key(g)<key(best):
                        minimum.append(k)
                        break
        check(min(all_counts)[-1]==best,"recorded choice not optimal")
        winner=min(options)
        return dict(before=best,after=winner[-1],slack_change=winner[0],contenders=len(options),
                    minimum=min(minimum,default=None))
    sides=[win_count(s) for s in (1,-1)]
    forced=min(a["minimum"] for a in sides if a["minimum"] is not None)
    check(forced==len(changed),"not a minimum perturbation")
    before={i for side in sides for i in side["before"]}
    after={i for side in sides for i in side["after"]}
    check(before!=after and sorted(after)==sorted(rows.index(tuple(q)) for q in
          with_edits["result"]["coefficients"]),"wrong new set")
    check(list(sides[-1]["before"])==with_edits["chosen"] and
          list(sides[-1]["after"])==with_edits["competitor"],"wrong competitor")
    return dict(edits=changed,minimum=forced,sides=sides,same_label_freedom=sum(
        lo<hi for x,u,lo,hi,c,d in filled),prices=len(seen))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("results"))
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=alternatives(args.root)
    print(result,flush=True)
    if args.out:
        with args.out.open("xb") as file:
            file.write(raw(result))
