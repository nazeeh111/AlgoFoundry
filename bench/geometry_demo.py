"""Pack a small offline inference demo without any integer solutions.

Only inference-time inputs, continuous certificates and projection
coefficients are distributed. The browser must propose the integer
vectors and measure their error. The reference study audits all source
traces, including those used to test this implementation.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.centering import CHARTS,geometry
from algofoundry.instruments import Instrument
from algofoundry.signed_fields import SignedField
from algofoundry.response_solver import real
from algofoundry.rounding import frame
from algofoundry.train_correction import read
from algofoundry.two_attempts import require

EXAMPLES = (
    ("fringe-1-6-2-unequal","Split spectrum",
     "Estimate a contrast of two bands from 23 noisy samples and six signed measurements."),
    ("wave-0-6-2-uniform","Wave velocity",
     "Add the initial velocities on half a vibrating string given two time slices and six later readings."),
    ("wave-0-7-3-unequal","A regression",
     "The same string problem uses a different layout and error weights. Here the earlier search wins."),
    ("light-band","A new band",
     "Recover the sum in bins 2 through 6 of a 12-bin spectrum with five extra moment sensors."),
)


def strings(values):
    return [str(v) for v in values]


def public(key,title,goal):
    external = key=="light-band"
    if external:
        form = read("examples/light-band.json")
        spec = Instrument.parse(form["spec"])
    else:
        form = read("results/signed/reference/"+key+".json")["proof"]
        spec = SignedField.parse(form["spec"])
    b = form["bits"]
    opt = real(spec)[0]
    physical = frame(opt)
    schedules = {}
    for chart in CHARTS:
        rows = geometry(opt,physical,chart)
        schedules[chart] = [[u.pivot,str(u.scale),strings(u.column)] for u in rows]
    return dict(id=key,title=title,goal=goal,external=external,bits=b,budget=str(opt.limit),
                price=str(opt.real),tolerance=spec.tolerance,channels=spec.channels,weights=spec.noise,
                matrix=spec.extra,target=spec.target,den=str(opt.denominator),real=strings(opt.row),
                dual=strings(opt.dual),centroid=strings(physical.mean),scale=str(physical.den),
                spread=strings([row[j] for j,row in enumerate(physical.cov)]),
                varianceScale=str(physical.den*physical.scale),schedules=schedules)


def generate():
    history = read("results/centering/models/conditional.json")
    stages = [p["weights"] for p in history["stages"]]
    require(stages[-1]==read("model/centering.json"),"different checkpoint")
    examples = [public(*row) for row in EXAMPLES]
    data = read("results/centering/check.json")
    src = read("results/centering/inputs.json")
    excluded = read("results/signed-failures.json")["unreachable"]
    new = sum(q["key"] in excluded and k==0 for q,k in zip(src,data["failures"]["conditional"],strict=True))
    require((new,len(excluded))==(16,37),"prior result")
    return dict(stages=stages,weights_sha256=sha256(Path("model/centering.json").read_bytes()).hexdigest(),
                examples=examples,recovered=new,excluded=len(excluded))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    record="globalThis.GeometryCases="+json.dumps(generate(),sort_keys=True,separators=(",",":"))+";\n"
    with args.out.open("x") as file:
        file.write(record)
    print("Continuous inputs",len(record),"bytes")
