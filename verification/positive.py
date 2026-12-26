"""Verify the strengthened comparison and lower-bound transfer after refitting.

This audit uses the old audited physical readings. A different checker
rebuilds the nonnegative hinge cone, observation thresholds and source
optima. Here compare each direct request and every field tariff,
including the hindsight optimum and the full 4 x 4 cross-evaluation.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import runpy

v=runpy.run_path(str(Path(__file__).with_name("library.py")))
read,check,raw,Library,INDEX,ARMS,static,stage,cost,minimum=(
    v[k] for k in ("read","check","raw","Library","INDEX","ARMS","static","stage","cost","minimum"))
D=len(INDEX)


def fit(factors,old,table,lib):
    histories=lib.samples()
    actors={}
    report={}
    for n,label in (("stage-5","history"),("balanced","balanced")):
        sample=histories[label]
        actors[n]={}
        report[n]={}
        for m in ARMS:
            item=factors[n][m]["fit"]
            actors[n][m]=item["adaptive"]
            if m=="both":
                check(item==table["fits"][n],"wrong new fit")
            if m=="original":
                check(item==old[n],"different old fit")
        for m,permitted in lib.variants.items():
            rows=lib.subset(sample,permitted)
            cert=minimum(rows,factors[n][m]["fit"],4635 if (n,m)==("stage-5","both") else None)
            cross={n+"/"+k:cost(w,rows) for k,w in actors[n].items()}
            check(cross==factors[n][m]["cross"],"training cross-evaluation")
            report[n][m]=dict(verified=cert,cross=cross)
            print(n,m,cert["loss"],cert["roots"],flush=True)
    roster={n+"/"+m:q for n,t in actors.items() for m,q in t.items()}
    return report,roster


def programs(stronger,old):
    enhanced=v["order"]["actors"](stronger)
    final=enhanced["stage-5"]
    # Derive all placements directly from the prescribed plans.
    w=stronger["stage-5"]["adaptive"]
    priority=stronger["stage-5"]["static"]["prefix"]
    tail=[i for i in priority if i not in (2,3,11)]
    enhanced["analytic"]=dict(prefix=[2],test=2,cut=10**7,low=[11,3]+tail,high=[3,11]+tail)
    enhanced["reset"]=dict(w,cut=10**7)
    enhanced["reversed"]=dict(w,low=w["high"],high=w["low"])
    enhanced["original"]=old["stage-5"]["adaptive"]
    enhanced["original_fixed"]=old["stage-5"]["static"]
    check(final==w and all(s["prefix"] for s in enhanced.values()),"program construction")
    return enhanced


def observed(key,lib):
    r=read(Path("results/fields/cases")/(key+".json"))
    doc=read(Path("results/read-transfer")/(key+".json"))
    reference=dict(r["reference"],spec=r["spec"])
    borders=lib.bounds(reference)
    ceiling=(F(reference["real"])*(1<<reference["bits"]))*(1+F(r["spec"]["tolerance"]))
    n=doc["paths"]
    submitted=dict(doc["direct"])
    paths=[]
    for i,(x,flag) in enumerate(zip(doc["stored"],doc["verdict"],strict=True)):
        hit=lib.observe(x,borders)
        old=hit&lib.fixed
        truth=(submitted[i]<=ceiling) if flag=="?" else (flag=="1")
        check(bool(old)==(flag!="?") and all((lib.rows[j][-1]<0)==truth for j in hit),
              "inadmissible proof or changed price")
        paths.append((x,hit))
    check(len(paths)==n==1<<(len(r["spec"]["channels"])-1),"path count")
    return paths,doc


def prefix_floor(rows):
    """Even a new choice for every continuation, with hindsight, cannot
    do better than purchasing the shortest compatible proof support."""
    total=0
    first=1<<11
    for _,s in rows:
        if first in s:
            total+=1
        else:
            total+=min(((a|first|b).bit_count() for a in s for b in (1<<2,1<<3)),default=D)
    return total


def contrast(family,lib,root,verifier,detail,actors,plans):
    sums={m:Counter() for m in ARMS}
    scaled={m:Counter() for m in ARMS}
    combined=Counter()
    weighted=Counter()
    ceiling=Counter()
    records=verifier["records"]
    keys=[s for s in v["prior"]["control"]["keys"](False) if s.startswith(family+"-")]
    check(set(keys)==set(records) and len(keys)==216,"instrument changes")
    for j,key in enumerate(keys,1):
        data,doc=observed(key,lib)
        n=len(data)
        mult=256//n
        targets=records[key]
        check(set(targets)==set(ARMS),"arms")
        for m,options in lib.variants.items():
            rows=lib.subset(data,options)
            minimum,order=static(stage(rows),n)
            costs={name:cost(w,rows) for name,w in actors.items()}
            costs.update(oracle=minimum,direct=sum(not s for x,s in rows))
            check(targets[m]==dict(costs,order=order),"incorrect fixed or fitted cost")
            sums[m].update(costs)
            scaled[m].update({k:t*mult for k,t in costs.items()})
            if m=="both":
                prices={k:cost(plan,rows) for k,plan in plans.items()}
                counts=Counter(min((h.bit_count() for h in hit),default=0) for x,hit in rows)
                prices.update(oracle=minimum,lower=sum((k or D)*t for k,t in counts.items()),
                    old_menu=doc["actors"]["stage-5"]["total"],old_oracle=doc["actors"]["oracle"]["total"])
                check(detail[key]==dict(costs=prices,counts=[list(z) for z in sorted(counts.items())],
                      n=n,oracle=order),"deployment accounting")
                combined.update(prices)
                weighted.update({k:t*mult for k,t in prices.items()})
                bound=prefix_floor(rows)
                check(bound<=prices["stage-5"],"reported program violates bound")
                ceiling.update(dict(bound=bound,scaled=bound*mult,single_first=counts[1]*mult,
                                     direct=costs["direct"]))
        if j%54==0:
            print(family,j,flush=True)
    check(verifier==dict(raw=sums,scaled=scaled,records=records),"factorial bill totals")
    check(read(root/(family+".json"))==dict(raw=combined,scaled=weighted),"full bill totals")
    return dict(fixed=[scaled[k]["oracle"] for k in ARMS],bills=weighted,bound=ceiling)


def audit(folder,factors):
    table=read(folder/"fit.json")
    lib=Library(table["rules"])
    old={n:read(Path("results/read-order")/(n+".json")) for n in table["fits"]}
    records=read(factors/"fit.json")
    source,actors=fit(records,old,table,lib)
    check(source["stage-5"]["both"]["verified"]["seconds"]["11"]==[[2],[3]] and
          source["stage-5"]["both"]["verified"]["roots"]==[11],"second readings not forced")
    plans=programs(table["fits"],old)
    detail=read(folder/"detail.json")
    check(len(detail)==432,"case count")
    field={}
    for fam in ("heat","aperture"):
        data=read(factors/(fam+".json"))
        result=contrast(fam,lib,folder,data,detail,actors,plans)
        result["old_worst"]=read(Path("results/read-sensitivity-check.json"))[fam+"-stage-5"]["one"][1]
        result["guaranteed_penalty"]=result["bound"]["scaled"]-result["old_worst"]
        field[fam]=result
        print(fam,result,flush=True)
    return dict(training=source,field=field)


if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,default=Path("results/positive"))
    a.add_argument("--factors",type=Path,default=Path("results/proof-change"))
    a.add_argument("--out",type=Path,required=True)
    args=a.parse_args()
    result=audit(args.root,args.factors)
    with args.out.open("xb") as target:
        target.write(raw(result))
