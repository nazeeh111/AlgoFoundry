"""Progressive fitting from unpriced proposals.

This executable takes only calibration depths and problem statements
plus the partitions derived from them. The interface charges each newly
tested integer formula once, even if charts share it.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path

from algofoundry.center_fit import Guide, SENSORS, fit
from algofoundry.centering import UNIT
from algofoundry.train_correction import read, save, clock, duration
from algofoundry.two_attempts import require
from .centering_data import digest,spec_for,GROUPS

METHODS = ("conditional","fixed","incident","dual","opposite","permuted")


def permute(rows):
    source = sorted(rows,key=lambda r:sha256(("permuted/"+r["key"]).encode()).digest())
    return [dict(r,features=s["features"]) for r,s in zip(rows,source,strict=True)]


def update(inputs,rows,previous,method):
    """One optimal update. Do not use reference solutions or other actors."""
    require(method in METHODS,"unknown training method")
    statements = [spec_for(u) for u in inputs]
    require(len(rows)==len(inputs) and len(previous)<=len(inputs),"training cover")
    labels = previous+[{} for _ in range(len(rows)-len(previous))]
    prices = []
    def ask(i,j):
        spec = statements[i]
        g = 1 << inputs[i]["bits"]
        z = spec.construct(rows[i]["coords"][j],g)
        price = spec.test(z,g)
        prices.append(price)
        return bool(price>rows[i]["limit"])
    styles = {"incident":(0,), "dual":(1,)}.get(method,(0,1))
    sensors = () if method=="fixed" else SENSORS
    use = permute(rows) if method=="permuted" else rows
    w,learned,trace = fit(use,ask,initial=labels,styles=styles,sensors=sensors,
                          inverted=method=="opposite")
    require(Guide.load(w.export())==w and sum(len(r["asks"]) for r in trace)==len(prices),
            "query count or model did not round trip")
    return learned,dict(n=len(rows),weights=w.export(),prices=prices,
                        trace=trace,queries=sum(map(len,learned)))


def stock(inputs,folder):
    rows = []
    for u in inputs:
        require(set(u)=={"spec","key","bits"} and u["spec"]["family"] in GROUPS, "unexpected input")
        k = u["key"]
        require(k==Path(k).name and not k.startswith("."),"bad key")
        r = read(folder/(k+".json"))
        require(r["key"]==k and r["source"]==digest(u) and r["unit"]==UNIT,
                "stale compilation")
        rows.append(r)
    return rows


def run(inputs,folder,out,timing,methods):
    src = read(inputs)
    n = len(src)
    require(n==len({u["key"] for u in src})==816 and
            Counter(u["spec"]["family"] for u in src)==dict(heat=216,aperture=216,
                wave=192,fringe=192),"unexpected training population")
    requirements = [u["spec"]["family"] for u in src]
    require(requirements==sorted(requirements,key=GROUPS.index),"stage order")
    rows = stock(src,folder)
    out.mkdir(exist_ok=True,parents=True)
    timing.mkdir(exist_ok=True,parents=True)
    for name in methods or METHODS:
        report = dict(method=name,inputs=digest(src),traces=digest(rows),stages=[])
        known = []
        costs = []
        ends = (216,432,624,816) if name=="conditional" else (n,)
        for end in ends:
            tick = clock()
            known,part = update(src[:end],rows[:end],known,name)
            elapsed = duration(tick)
            report["stages"].append(part)
            costs.append(elapsed)
            print(name,end,part["trace"][-1]["loss"],len(part["trace"]),
                  part["queries"],part["weights"],elapsed,flush=True)
        save(out/(name+".json"),report)
        save(timing/(name+".json"),dict(check=digest(report),fits=costs))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("inputs","folder","out","timing"):
        p.add_argument("--"+arg,type=Path,required=True)
    p.add_argument("--methods",nargs="+",choices=METHODS)
    run(**vars(p.parse_args()))
