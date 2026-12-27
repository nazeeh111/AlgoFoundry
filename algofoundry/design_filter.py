"""Construct a new measurement formula with the released geometry policy.

Example: python -m algofoundry.design_filter examples/light-band.json
The application input contains only the operator, labels and supplied
precision. The model package requires no experimental history.
"""
from argparse import ArgumentParser
from pathlib import Path
from fractions import Fraction as F
from .center_fit import Guide
from .centering import descriptors
from .fields import Field
from .instruments import Instrument
from .rounding import frame
from .signed_fields import SignedField
from .response_solver import real
from .scan_search import read,save
from .two_attempts import require
import json

WEIGHTS = Path(__file__).resolve().parents[1]/"model"/"centering.json"


def design(problem,weights):
    require(set(problem)=={"spec","bits"},"provide a spec and a bit count only")
    data,bits = problem["spec"],problem["bits"]
    require(type(bits) is int and 0<=bits<=80,"bit count must be an integer in [0,80]")
    family = data["family"]
    cls = (Instrument if family in ("ray","moment") else
           SignedField if family in ("fringe","wave") else Field)
    spec = cls.parse(data)
    model = Guide.load(weights)
    opt,_ = real(spec)
    gain = 1<<bits
    features = descriptors(frame(opt),gain)
    kind,tick = model.select(features)
    calls = list(model.propose(opt,bits))
    for result in calls:
        price = spec.test(result["row"],gain)
        require(price==result["cost"] and result["success"]==(price<=opt.limit*gain),
                "an inconsistent bound was reported")
        result["max_error"] = str(F(price,gain))
    return dict(gain=gain,real=str(opt.real),budget=str(opt.limit),features=features,
                geometry=kind,tick=tick,unit=model.unit,success=calls[-1]["success"],
                trials=calls)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--weights",type=Path,default=WEIGHTS)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    result=design(read(args.input),read(args.weights))
    if args.out:
        save(args.out,result)
    print(json.dumps(result,indent=2))
