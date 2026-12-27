"""Post-panel training tie ranges on new measurements, including all cut positions.

This is a diagnostic with access to the complete target. Observations
used here never feed an update, a comparison actor or its trial budget.
"""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.center_ties import Transfer
from algofoundry.centering import Chart,CHARTS
from algofoundry.instruments import Instrument
from algofoundry.response_solver import real
from algofoundry.rounding import frame
from algofoundry.centering import descriptors
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require
from .instrument_panel import inputs
from .signed_study import digest,record,prior,paths

GROUPS = ("ray","moment","ray-shift","moment-shift","total")


def probe(src,ranges):
    k = src["key"]
    g = 1<<src["bits"]
    spec = Instrument.parse(src["spec"])
    opt,_ = real(spec)
    base = frame(opt)
    measurements = {}
    curves = []
    partitions = []
    cells = 0
    def ask(z):
        if z not in measurements:
            measurements[z] = spec.test(spec.construct(z,g),g)
        return int(measurements[z]>opt.limit*g)
    for kind,spans in zip(CHARTS,ranges,strict=True):
        view = Chart.build(opt,src["bits"],kind,raw=base)
        functions = []
        pieces = []
        for a,b in spans:
            while a<=b:
                hi,points = view.cell(a,b)
                cells += 1
                first,second = [list(t.coords) for t in points]
                if pieces and pieces[-1][1]+1==a and pieces[-1][2:]==[first,second]:
                    pieces[-1][1]=hi
                else:
                    pieces.append([a,hi,first,second])
                price = ask(tuple(first))*(1+ask(tuple(second)))
                if functions and functions[-1][1]+1==a and functions[-1][2]==price:
                    functions[-1][1] = hi
                else:
                    functions.append([a,hi,price])
                a = hi+1
        curves.append(functions)
        partitions.append(pieces)
    return dict(key=k,source=digest(src),cells=cells,features=descriptors(base,g),loss=curves,
                intervals=partitions,prices=[[list(x),y] for x,y in sorted(measurements.items())])


def ranges(records,models):
    groups = {}
    for key in GROUPS:
        family,_,shift = key.partition("-")
        subset = [r for r in records if key=="total" or
                  (r["key"].startswith(family+"-") and (not shift or r["key"].endswith("-shift")))]
        target = Transfer(subset)
        values = [target.evaluate(model) for model in models]
        last = values[-1]
        best = last["minimum"]["cost"]
        worst = last["maximum"]["cost"]
        fixed = target.evaluate(models[-1],fixed=True)
        groups[key] = dict(n=len(subset),bounds=values,fixed=fixed,
                           all_beat_every_fixed=worst<fixed["minimum"]["cost"],
                           some_beat_every_fixed=best<fixed["minimum"]["cost"],
                           uniform_over_stages=all(worst<q["minimum"]["cost"] for q in values[:-1]))
    return groups


def run(seed,source,out,timing,models,audit):
    closed = read(audit)
    require(closed["seed"]==seed,"close the panel first")
    data = inputs(seed,source)
    require(closed["totals"]["tasks"]==len(data),"panel incomplete")
    optimizers = read(models)
    folder,watch = paths(out,timing,"ties")
    records = []
    for i,row in enumerate(data,1):
        name = row["key"]+".json"
        item = prior(folder/name,watch/name)
        if item is None:
            stamp = clock()
            item = probe(row,optimizers["windows"])
            record(folder/name,watch/name,item,dict(compute=duration(stamp)))
        require(item["source"]==digest(row),"changed telemetry")
        records.append(item)
        if i%24==0:
            print("disjoint windows",i,flush=True)
    stamp = clock()
    groups = ranges(records,optimizers["models"])
    results = dict(seed=seed,registry=digest(closed),models=digest(optimizers),
                   cases=digest(records),groups=groups)
    record(out/"tie-groups.json",timing/"tie-total.json",results,dict(compute=duration(stamp)))
    for k,v in groups.items():
        print(k,[(z["minimum"]["cost"],z["maximum"]["cost"]) for z in v["bounds"]+[v["fixed"]]])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("source","out","timing","audit"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--models",type=Path,default=Path("results/centering/optima.json"))
    p.add_argument("--seed",required=True)
    run(**vars(p.parse_args()))
