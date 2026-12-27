"""Verify the two median endpoints by strict and weak subgradient tests."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from math import isfinite
from pathlib import Path
import runpy

base = Path(__file__).parent
ops = runpy.run_path(str(base/"instruments.py"))
score = runpy.run_path(str(base/"signed_results.py"))
c = runpy.run_path(str(base/"centering.py"))
check,token,raw,read = [c[k] for k in ("check","token","raw","read")]
names = ("fixed","centroid","learned")


def validate(doc,item,old):
    system = ops["system"](doc["spec"])
    w = doc["spec"]["noise"]
    g = 1<<doc["bits"]
    _,_,offset,basis = system
    H = list(zip(*basis))
    z = old[0]["coords"].copy()
    for j,pair in enumerate(item["trace"]):
        lo,hi = map(F,pair)
        check(lo<=hi,"negative median interval")
        others = z.copy()
        others[j] = 0
        bias = [g*v+ops["dot"](r,others) for v,r in zip(offset,H,strict=True)]
        for x,lower in ((lo,True),(hi,False)):
            plus,minus,equal = 0,0,0
            for b,a,cost in zip(bias,basis[j],w,strict=True):
                slope = (b+a*x)*a
                if slope>0:
                    plus += abs(a)*cost
                elif slope<0:
                    minus += abs(a)*cost
                else:
                    equal += abs(a)*cost
            # The left endpoint has strictly less than half the weight
            # strictly to the left. The right endpoint has the dual property.
            check(abs(plus-minus)<=equal and
                  (plus<minus+equal if lower else minus<plus+equal),"non-extreme median")
        z[j] = round(sorted((lo,F(z[j]),hi))[1])
    check(len(item["trace"])==len(basis) and (z==old[0]["coords"])==item["fallback"],
          "incorrect fallback")
    if item["fallback"]:
        z = old[1]["coords"]
    check(z==item["coords"],"changed proposed filter")
    formula = [v*g+ops["dot"](r,z) for v,r in zip(offset,H,strict=True)]
    cost = ops["physical"](doc["spec"],system,doc["bits"],formula)
    success = cost<=g*F(doc["real"])*(1+F(doc["spec"]["tolerance"]))
    check(item["price"]==cost and success is item["success"],"wrong new decision")
    return success


def verify(root,reference,audit,retry,timing):
    model,receipt,original = read(retry),read(timing),read(audit)
    check(model["seed"]==original["seed"] and model["source"]==token(original) and
          receipt["signature"]==token(model),"unbound alternative")
    tasks = list(ops["keys"](model["seed"]=="geometry-fixture"))
    check(set(tasks)==set(receipt["work"])==set(model["cases"]),"retry inventory")
    summary = {}
    for label in ("ray","moment"):
        parts = {n:Counter(early=0,eligible=0,old=0,rescued=0,improved=0,
                           regressed=0,loss=0,median_problems=0,fallback=0) for n in names}
        differences = {n:{} for n in names if n!="learned"}
        for k in tasks:
            if not k.startswith(label+"-"):
                continue
            proof = read(reference/"reference"/(k+".json"))["proof"]
            given = read(root/"local"/(k+".json"))["runs"]
            alternatives = model["cases"][k]
            timers = receipt["work"][k]
            expected = {n for n in names if len(given[n]["trials"])==2}
            check(set(alternatives)==set(timers)==expected,"not an earlier failure")
            loss = {}
            for n in names:
                if n not in expected:
                    parts[n]["early"]+=1
                    loss[n] = 0
                    continue
                check(set(timers[n])=={"cpu","wall"} and
                      all(isfinite(t) and t>=0 for t in timers[n].values()),"time")
                old = given[n]["trials"]
                resumed = validate(proof,alternatives[n],old)
                previous = old[1]["success"]
                loss[n] = 1 if resumed else 2
                parts[n].update(eligible=1,old=previous,rescued=resumed,loss=loss[n],
                    improved=int(not previous and resumed),regressed=int(previous and not resumed),
                    median_problems=len(proof["spec"]["channels"]),fallback=alternatives[n]["fallback"])
            for n in differences:
                differences[n][k] = loss[n]-loss["learned"]
        summary[label] = dict(agents=parts,comparisons={n:score["compare"](d) for n,d in differences.items()})
    check(summary==model["groups"],"changed retry summary")
    return summary


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("root","reference","audit","retry","timing","out"):
        p.add_argument("--"+key,type=Path,required=True)
    args=vars(p.parse_args())
    dest=args.pop("out")
    result=verify(**args)
    with dest.open("xb") as out:
        out.write(raw(result))
    print("Recomputed both coordinate sweeps and all prices.")
