"""A supplemental matched-submission control with extra scalar solves.

Replay the first attempt from an already audited panel. When it failed,
construct one new formula using the disclosed first coordinates only.
If no coordinate moves, keep the originally scheduled second choice.
This experiment has a separate arithmetic budget and separate accounting.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from algofoundry.coordinate_repair import repair
from algofoundry.instruments import Instrument
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require
from .instrument_panel import inputs
from .signed_study import digest
from .signed_metrics import paired

POLICIES = ("centroid","fixed","learned")


def replacement(spec,g,first,backup):
    coords,trace = repair(spec,g,first)
    fallback = coords==first
    if fallback:
        coords = backup
    row = spec.construct(coords,g)
    return dict(coords=coords,trace=trace,fallback=fallback,price=spec.test(row,g))


def run(seed,source,root,reference,audit,out,timing):
    tasks = inputs(seed,source)
    closed = read(audit)
    require(closed["seed"]==seed and closed["registry"]==digest(read(root/"actors.json")),
            "closed primary experiment required")
    replay = {}
    workloads = {}
    for rec in tasks:
        key = rec["key"]
        spec = Instrument.parse(rec["spec"])
        g = 1<<rec["bits"]
        data = read(root/"local"/(key+".json"))["runs"]
        logs = {}
        times = {}
        # No second outcome is used to decide whether to switch.
        for name in POLICIES:
            trials = data[name]["trials"]
            if trials[0]["success"]:
                continue
            stamp = clock()
            item = replacement(spec,g,trials[0]["coords"],trials[1]["coords"])
            times[name] = duration(stamp)
            logs[name] = item
        # Validate the new proposals only after the choices are fixed.
        real = F(read(reference/"reference"/(key+".json"))["proof"]["real"])
        for value in logs.values():
            value["success"] = value["price"]<=real*g*(1+F(spec.tolerance))
        replay[key] = logs
        workloads[key] = times
    results = {}
    for label in ("ray","moment"):
        groups = {name:Counter() for name in POLICIES}
        totals = {}
        for key,changes in replay.items():
            if not key.startswith(label+"-"):
                continue
            data = read(root/"local"/(key+".json"))["runs"]
            totals[key] = {}
            for name in POLICIES:
                trials = data[name]["trials"]
                added = int(name in changes)
                previous = int(added and trials[-1]["success"])
                rescued = int(added and changes[name]["success"])
                loss = 2*added-rescued
                totals[key][name] = loss
                groups[name].update(eligible=added,early=1-added,old=previous,rescued=rescued,
                     improved=int(rescued>previous),regressed=int(previous>rescued),loss=loss,
                     median_problems=len(trials[0]["coords"])*added,
                     fallback=int(added and changes[name]["fallback"]))
        contrast = {k:paired({q:r[k]-r["learned"] for q,r in totals.items()})
                    for k in ("centroid","fixed")}
        results[label] = dict(agents=groups,comparisons=contrast)
    report = dict(seed=seed,source=digest(closed),cases=replay,groups=results)
    save(out,report)
    save(timing,dict(signature=digest(report),work=workloads))
    print(results,flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("source","root","reference","audit","out","timing"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--seed",required=True)
    run(**vars(p.parse_args()))
