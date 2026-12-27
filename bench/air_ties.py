"""Post hoc, within-episode sensitivity of the pricing comparison to all ties."""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.shared_ties import Orders
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.trial_curves import TrainingEpisode
from algofoundry.trial_priority import schedule
from .air_certificates import flatten
from .centering_data import digest


def run(root,out,timing):
    original=read(root/"study.json")
    rows,labels,groups,names=flatten(original)
    registry=original["experiments"]["registry"]
    proposal=tuple(registry["actors"]["direct-4"])
    rival=tuple(registry["actors"]["direct-3"])
    checks=read(root/"study-check.json")
    total=0
    rows_out={}
    times={}
    for k,g in zip(names,groups,strict=True):
        start=clock()
        trace=TrainingEpisode([schedule(rows[i]) for i in g],[labels[i] for i in g],
                              registry["seed"]+"/"+k)
        book=Orders(trace)
        result=book.compare(proposal,"impact")
        # A supplementary comparison with the predecessor. To demonstrate
        # possible sign changes only, use the preceding optimizer's two
        # orders together with orders favoring one success/failure tie class.
        trials=[result[q]["order"] for q in ("positive","negative")]
        trials.extend(sorted(book.items,key=lambda item:((item in trace.bad)==late,trace.rank[item]))
                      for late in (False,True))
        candidates=[]
        for order in trials:
            x,y=book.replay(proposal,order),book.replay(rival,order)
            candidates.append(len(x)-len(y))
        base=checks["episodes"][k]["actors"]
        rows_out[k]=dict(result,reference=base["direct-4"]["price"]-base["impact"]["price"],
                         earlier=candidates,states=len(trace.cache))
        total+=result["positive"]["compatible"]
        times[k]=duration(start)
    doc=dict(episodes=rows_out,original=digest(checks))
    save(out,doc)
    save(timing,dict(source=digest(doc),times=times))
    print("compatible pairs",total,flush=True)
    for kind in ("pm25","dewpoint",""):
        z=[r for k,r in rows_out.items() if k.endswith(kind)]
        print(kind,len(z),sum(-r["negative"]["delta"] for r in z),sum(r["reference"] for r in z),
              sum(r["positive"]["delta"] for r in z),sum(min(r["earlier"]) for r in z),
              sum(max(r["earlier"]) for r in z),flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/experiment-order"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
