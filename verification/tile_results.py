"""Reconstruct every comparison with subset sums on complete batches."""
from argparse import ArgumentParser
from math import comb
from collections import Counter
from pathlib import Path
import runpy

catalog=runpy.run_path(str(Path(__file__).with_name("tile_catalog.py")))
parse,token,check,write=(catalog[k] for k in ("parse","token","check","write"))
FIXTURE=catalog["FIXTURE"]
BILLS=["hash","direct","predicted","memory","impact","hybrid"]
CONTROLS=["support","near","linear","permuted","remove-products"]
STAGES=["update-%d"%i for i in range(2,7)]
EXTRAS=["forced","uncertainty","first-both"]


def tail(differences):
    """Choose a subset of magnitudes whose sum does not exceed total deficits."""
    limit=sum(-t for t in differences if t<0)
    hist=Counter(abs(t) for t in differences if t)
    p=[1]+[0]*limit
    for d,c in hist.items():
        result=[0]*(limit+1)
        for r in range(min(c,limit//d)+1):
            factor=comb(c,r)
            for j in range(r*d,limit+1):
                result[j]+=p[j-r*d]*factor
        p=result
    return dict(pairs=len(differences),wins=sum(t>0 for t in differences),
                losses=sum(t<0 for t in differences),saved=sum(differences),
                numerator=sum(p),denominator=2**sum(hist.values()))


def aggregate(entries):
    def add(vectors):
        return [sum(row[j] for row in vectors) for j in range(4)]
    return dict(price=sum(t["price"] for t in entries),
                rejected=sum(t["rejected"] for t in entries),
                probes=sum(t["probes"] for t in entries),
                fits=sum(t["rejected"]+1 for t in entries),
                curve=[add([t["curve"][j] for t in entries]) for j in range(5)],
                final=add([t["final"] for t in entries]))


def decide(g,actors,primary):
    def across(required,tag="",cost="price"):
        for a in required:
            for family in ("rotor","cross"):
                mark=g[family+tag]["comparisons"][a][cost]
                if mark["saved"]<1 or mark["denominator"]<=20*mark["numerator"]:
                    return False
        return True
    rivals=set(actors)-{primary}
    flags=dict(panel=across(rivals),chronology=across(["mixed"]),transfer=across(BILLS),
               weights=across(CONTROLS),history=across(STAGES),quality=across(rivals,cost="loss16"),
               shifted=across(rivals,tag="-shift"))
    flags["combined"]=all(flags.values())
    return flags


def audit(receipt,panel,folder,report,identity):
    seed=receipt["seed"]
    dev=seed==FIXTURE
    target="support" if dev else "learned"
    check(identity["origin"]==token(receipt) and identity["groups"]==len(receipt["registry"])
          and identity["rows"]==8*len(receipt["registry"]) and
          set(identity["overlap"])==({"history"} if dev else {"history","pilot"}),"identity")
    for key,x in identity["overlap"].items():
        check(x["repeated_groups"]==0 and x["largest_multiplicity"]==1 and
              x["old_groups"]==x["unique_groups"]=={"history":164,"pilot":8}[key],"overlap")
    check(panel["seed"]==seed and panel["catalog"]==token(receipt) and
          panel["budgets"]==[0,8,16,32,64],"origin or snapshot budget")
    families=["line","ball"] if dev else ["rotor","cross"]
    expected=set(BILLS+CONTROLS+STAGES+EXTRAS+["mixed","learned"])
    if dev:
        expected={"hash","direct","predicted","impact","hybrid","support","near",*EXTRAS}
    parts={}
    for label in families:
        names=["%s-%02d"%(label,i) for i in range(4 if dev else 32)]
        parts[label]=names
        if not dev:
            parts[label+"-regular"]=names[:16]
            parts[label+"-shift"]=names[16:]
    parts["all"]=parts[families[0]]+parts[families[1]]
    cases=panel["groups"]
    check(set(panel["traces"])==set(panel["measurements"])==expected and
          set(cases)==set(parts["all"]) and [n for n,_ in receipt["registry"]]==parts["all"],
          "dropped actor or group")
    for key,cell in cases.items():
        check(set(cell)==expected,"local panel")
        for v in cell.values():
            check(v["solution"]==cell[target]["solution"] and v["final"]==cell[target]["final"] and
                  set(v)=={"price","rejected","probes","solution","curve","final"} and
                  all(type(v[x]) is int and v[x]>=0 for x in ("price","rejected","probes")) and
                  v["price"]>=v["rejected"] and len(v["curve"])==5,"scope or receipt")
            for loss,first,solved,win in [*v["curve"],v["final"]]:
                check(all(type(x) is int for x in (loss,first,solved,win)) and
                      0<=first<=solved<=8 and 0<=win<=solved and loss==16-first-solved,
                      "inconsistent first or retry count")
            for j,b in enumerate((0,8,16,32,64)):
                if b>=v["price"]:
                    check(v["curve"][j]==v["final"],"post-certificate change")
                check(v["curve"][j][0]>=v["final"][0],"better than verified optimum")
            check(v["curve"][0]==cell[target]["curve"][0],"different initial state")
    groups={}
    for part,keys in parts.items():
        totals={}
        pairs={}
        for name in expected:
            totals[name]=aggregate([cases[k][name] for k in keys])
            if name!=target:
                pairs[name]=dict(price=tail([cases[k][name]["price"]-cases[k][target]["price"]
                                            for k in keys]),
                                 loss16=tail([cases[k][name]["curve"][2][0]-
                                              cases[k][target]["curve"][2][0] for k in keys]))
        groups[part]=dict(n=len(keys),actors=totals,comparisons=pairs)
    clocks={}
    for name in expected:
        tm=parse(folder/(name+"-time.json"))
        check(panel["measurements"][name]==token(tm),"clock commitment")
        raw=list(tm["actor"].values())
        check(len(raw)==len(cases) and len({v[1] for v in raw})==1,"timer")
        clocks[name]=dict(ticks=sum(row[0] for row in raw),rate=raw[0][1],
                          child=tm["child_seconds"],parent_ns=tm["parent_ns"])
    setup=parse(folder/"setup.json")
    check(token(setup)==panel["setup"],"common setup")
    decision={} if dev else decide(groups,expected,target)
    claim=dict(actor=target,groups=groups,source=token(panel),clocks=clocks,seed=seed,
               setup=setup,decisions=decision)
    check(token(claim)==token(report),"comparison or decision mismatch")
    return dict(seed=seed,summary=token(claim),identity=token(identity),decisions=decision,cases=8*len(cases),
                prices=sum(r["price"] for g in cases.values() for r in g.values()),
                comparisons=(len(expected)-1)*len(groups)*2,actors=len(expected))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("catalog","checked","folder","report","identity","out"):
        cli.add_argument("--"+key,type=Path,required=True)
    a=cli.parse_args()
    result=audit(parse(a.catalog),parse(a.checked),a.folder,parse(a.report),parse(a.identity))
    write(a.out,result)
    print(result)
