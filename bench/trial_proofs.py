"""Minimum evidence for a specified, exact empirical minimizer on known outcomes."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.train_correction import clock,duration,save
from algofoundry.trial_priority import schedule
from algofoundry.trial_curves import TrainingEpisode
from algofoundry.trial_certificate import evidence
from .trial_training import source,TIE
from .centering_data import digest


def prove(records,labels,ids,tie):
    proofs=[]
    times=[]
    for i,group in enumerate(ids):
        stamp=clock()
        ep=TrainingEpisode([schedule(records[j]) for j in group],
                           [labels[j] for j in group],f"{tie}/{i}")
        claim=evidence(ep)
        times.append(duration(stamp))
        proofs.append(dict(claim,group=group,solves=len(ep.cache)))
        print(i,claim["minimum"],len(claim["cuts"]),claim["states"],flush=True)
    doc=dict(source=digest(records),responses=digest(labels),proofs=proofs)
    return doc,dict(source=digest(doc),episodes=times)


def run(root,out,timing):
    stamp=clock()
    records,labels,ids=source(root)
    prep=duration(stamp)
    data,measure=prove(records,labels,ids,TIE)
    save(out,data)
    save(timing,dict(measure,prepare=prep))
    print("minimum",sum(t["minimum"] for t in data["proofs"]))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    for name in ("out","timing"):
        p.add_argument("--"+name,type=Path,required=True)
    run(**vars(p.parse_args()))
