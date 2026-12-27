"""Post-study computation of an exact lower bound for every coded episode."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require
from .trial_proofs import prove
from .centering_data import digest


def flatten(doc):
    records=[]
    labels=[]
    ids=[]
    names=[]
    for name,x in sorted(doc["inputs"].items()):
        names.append(name)
        ids.append(list(range(len(records),len(records)+len(x["traces"]))))
        for r,z in zip(x["traces"],x["calibration"],strict=True):
            labels.append([z["pay"][j]>z["limit"] for j in r["programs"]])
            records.append(r)
    return records,labels,ids,names


def run(root,out,timing):
    stamp=clock()
    doc=read(root/"study.json")
    check=read(root/"study-check.json")
    records,labels,ids,names=flatten(doc)
    require(names==sorted(check["episodes"]) and len(names)==84 and len(records)==778,"incomplete study")
    prep=duration(stamp)
    data,measure=prove(records,labels,ids,"retrospective")
    report=dict(data,names=names,study=digest(check))
    save(out,report)
    save(timing,dict(measure,source=digest(report),prepare=prep))
    print("minimum",sum(t["minimum"] for t in data["proofs"]))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    for name in ("out","timing"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
