"""Independent replay of the complete family-order tree.

The guide checker derives physical price vectors before replay.
A sibling's labels cannot enter a prefix. Only the ordering of
training examples changes and the order-free solution must coincide.
"""
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path
import runpy

v=runpy.run_path(str(Path(__file__).with_name("center_fit.py")))
check,read,token,raw=[v[k] for k in ("check","read","token","raw")]
FAMILIES=dict(A="aperture",F="fringe",H="heat",W="wave")


def panel(root,folder,timing,out):
    audit=read(root/"check.json")
    rows=read(root/"traces.json")
    check(token(rows)==audit["traces"],"unaligned data")
    table=[v["measure"](r,*v["c"]["proof"](r["key"])) for r in rows]
    check(token(table)==audit["price_table"],"price mismatch")
    names={k:[i for i,r in enumerate(rows) if r["key"].split("-")[0]==label]
           for k,label in FAMILIES.items()}
    series=["".join(k) for size in range(1,5) for k in permutations(FAMILIES,size)]
    check(len(series)==64,"coverage")
    for d in folder,timing:
        check({str(k.stem) for k in d.glob("*.json")}==set(series),"prefix inventory")
    prior=read(root/"models/conditional.json")["stages"]
    complete={}
    summary={}
    labels={"":[]}
    digests={}
    for name in series:
        parent=name[:-1]
        doc=read(folder/(name+".json"))
        tm=read(timing/(name+".json"))
        check(doc["source"]=={k:audit[k] for k in ("inputs","traces")} and doc["order"]==name
              and token(doc)==tm["receipt"] and min(tm["fit"].values())>=0,"source or clock")
        fit=doc["fit"]
        if "HAWF".startswith(name):
            check(fit==prior[len(name)-1],"different chronological arm")
        ids=[i for key in name for i in names[key]]
        cache=[d.copy() for d in labels[parent]]+[{} for _ in names[name[-1]]]
        stage=v["replay"](fit,"conditional",[rows[i] for i in ids],[table[i] for i in ids],cache)
        if len(name)<4:
            labels[name]=cache
        signature="".join(sorted(name))
        common=dict(weights=stage["weights"],loss=stage["minimum"])
        check(complete.setdefault(signature,common)==common,"dependence on example order")
        seen={(i,j) for i,label in zip(ids,cache,strict=True) for j in label}
        check(len(seen)==stage["observed"],"wrong number of distinct queries")
        if len(name)==4:
            digests[name]=seen
        summary[name]=dict(total=len(seen),added=stage["new"],rounds=stage["rounds"],
                           history=token(doc),queried=token(sorted(seen)))
        print("prefix",name,len(seen),flush=True)
    bills=[(r["total"],k) for k,r in summary.items() if len(k)==4]
    check(len(complete)==15 and len(bills)==24,"missing combinations")
    best,lo=min(bills)
    worst,hi=max(bills)
    result=dict(fits=complete,prefixes=summary,best=lo,worst=hi,spread=worst-best,
                common=len(set.intersection(*digests.values())),
                union=len(set.union(*digests.values())),shared=len(digests[lo]&digests[hi]))
    with out.open("xb") as f:
        f.write(raw(result))
    print("verified",best,lo,worst,hi,result["common"],result["union"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    for a in ("folder","timing","out"):
        p.add_argument("--"+a,type=Path,required=True)
    panel(**vars(p.parse_args()))
