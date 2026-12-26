"""Verify the active trajectory, direct bills and all filtered trials.

The predictions are matched to the older two-attempt experiment. Every
price including the skipped ones is checked separately. The independent
decision reconstruction uses exact measurements rather than a fitted
implementation of the filter.
"""
from argparse import ArgumentParser
from pathlib import Path
import runpy

r=runpy.run_path(str(Path(__file__).with_name("measurement_model.py")))
read,check,raw,dot=(r[k] if k!="dot" else r["f"]["dot"] for k in ("read","check","raw","dot"))


def inspect(root):
    archive=read(root/"screen/trials.json")
    bills=read(root/"screen/billing.json")
    program=read(root/"screen/program.json")
    r["analysis"]["check_program"](program)
    base=read(root/"influence/short/combined.json")
    full=read(root/"influence/full/combined.json")
    r["f"]["audit"]["bind"](root/"influence/full",root/"influence/short/combined.json")
    check(archive["closure"]==base["steps"] and
          archive["history"]==full["methods"]["capped"]["batches"],"different active history")
    rows={"blind":[], "secant":[(0,0,1,-2,0,0,0,0,0,0,0,0,1),(0,1,0,2,0,-4,2,0,0,0,0,0,-1)],
          "complete":sorted(a["coefficients"] for a in program["relations"] if a["coefficients"][-1])}
    for k in (1,2,3):
        key=f"stage-5-k{k}"
        rows[key]=read(root/"screen/fits"/(key+".json"))["model"]["coefficients"]
    totals={name:dict(direct={},measurements=0,priced=0,readouts=0) for name in rows}
    groups=[]
    count=nodes=0
    for (key,items),ref,old in zip(archive["paths"],read(root/"measurement-model/batch.json"),
                                   base["traces"],strict=True):
        check(key==ref["task"] and len(old)==len(items),"task alignment")
        case=r["f"]["Restricted"](dict(geometry=ref["geometry"],observed=items))
        limit=(case.opt+case.budget).__floor__()
        for (code,success),item in zip(items,old,strict=True):
            count+=1
            check(item["path"]==code,"altered acquisition path")
            p=r["f"]["audit"]["trace"](case,item)
            z,_=r["fractions"](case,p)
            for name,bank in rows.items():
                clock=totals[name]
                clock["measurements"]+=int(bool(bank))
                for row in bank:
                    clock["readouts"]+=1
                    if dot(row,(*z,limit+int(row[-1]<0)))<0:
                        check(success==(row[-1]<0),"incorrect decision")
                        break
                else:
                    clock["priced"]+=1
                    clock["direct"].setdefault(key,[]).append([code,item["cost"]])
        groups.append(list(r["f"]["helper"]["boxes"](case,case.start,r["f"]["A"],r["f"]["B"])))
        nodes+=len(case.features)
    check((archive["total"],archive["initial"],archive["prefixes"])==(count,sum(base["first"]),nodes),
          "incorrect work count")
    check(totals==bills,"wrong direct price charges")
    stats,shape,computed=r["f"]["audit"]["correct"](groups,None)
    check(archive["fits"]==[[a["loss"],a["chosen"],a["counts"],a["omitted_loss"]] for a in computed],
          "mismatched audit")
    first=archive["base"]
    check(first["loss"]==stats["loss"] and first["count"]==stats["optima"]
          and [first["x"],first["y"]]==computed[0]["chosen"],"full optimum")
    return dict(trajectories=count,prefixes=nodes,fits=len(computed),loss=stats["loss"],
                minimizers=stats["optima"],shape=shape,
                charges={k:[v["priced"],v["readouts"]] for k,v in totals.items()})


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    doc=inspect(args.root)
    print(doc)
    if args.out:
        with args.out.open("xb") as f:
            f.write(raw(doc))
