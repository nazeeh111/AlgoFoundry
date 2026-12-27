"""Does representing a previous solution suffice to learn a good chart?

A competing update is allowed to see one solution per calibration.
There are no new price trials. A path is counted even when the width-two
beam would discard it, and there may be many other attainable solutions.
"""
from argparse import ArgumentParser
from pathlib import Path
from algofoundry.center_fit import optimize
from algofoundry.centering import CHARTS, Chart, UNIT, descriptors
from algofoundry.response_solver import real
from algofoundry.rounding import frame
from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require
from .centering_data import digest,spec_for,strip


def winner(key):
    if key.split("-")[0] in ("heat","aperture"):
        return read("results/fields/cases/"+key+".json")["unknown"]["ascending"]["numerator"]
    return read("results/signed/reference/"+key+".json")["proof"]["x"]


def inputs():
    for u in strip():
        spec = spec_for(u)
        b = u["bits"]
        n = 1<<b
        z = winner(u["key"])
        opt = real(spec)[0]
        coordinates = spec.coordinates(z,n)
        require(tuple(z)==spec.construct(coordinates,n) and spec.norm(z)<=n*opt.limit,
                "unverified calibration result")
        raw = frame(opt)
        spans = [Chart.build(opt,b,k,raw=raw).represents(coordinates) for k in CHARTS]
        yield dict(key=u["key"],unit=UNIT,features=descriptors(raw,n),intervals=spans)


def curve(span,unit=UNIT):
    if span is None:
        return [(2*unit,1)]
    a,b = span
    require(0<=a<=b<=2*unit,"incorrect interval")
    return ([(a-1,1)] if a else [])+[(b,0)]+([(2*unit,1)] if b<2*unit else [])


def teach(rows):
    curves = [[curve(span) for span in row["intervals"]] for row in rows]
    missed,model,static,other = optimize(rows,curves)
    return dict(missed=missed,weights=model.export(),fixed=static.export(),alternatives=other,
                spans=rows)


def run(out,timing):
    start = clock()
    rows = []
    for item in inputs():
        rows.append(item)
        if len(rows)%48==0:
            print("intervals",len(rows),flush=True)
    require(len(rows)==816,"incomplete data")
    create = duration(start)
    begin = clock()
    model = teach(rows)
    fit = duration(begin)
    save(out,model)
    save(timing,dict(check=digest(model),geometry=create,fit=fit))
    print(model["weights"],model["missed"],create,fit,flush=True)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    run(**vars(p.parse_args()))
