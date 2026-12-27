"""Independent target intervals and attainable extrema from source ties.

The training optimum sets are validated by center_ties.py. This reader
intersects their action spans with exact target response partitions. The
alternative implementation enumerates target changes of a gate, then
scans a matrix. Here each elementary action carries a vector of losses
in descriptor order, with prefix and reversed suffix sums.
"""
from argparse import ArgumentParser
from bisect import bisect_right
from fractions import Fraction as F
from pathlib import Path
import runpy
import numpy as np

q = runpy.run_path(str(Path(__file__).with_name("instrument_panel.py")))
read,raw,check,token,ops,c = [q[k] for k in ("read","raw","check","token","ops","c")]
MODES = c["MODES"]


def intervals(templates,windows):
    spans = [(l,h,(("",()),)) for l,h in windows]
    for j in range(len(templates[0])-1):
        stages = []
        for a,b,item in spans:
            for start,end,branch in c["follow"]((a,b),item,j,templates):
                if stages and stages[-1][2]==branch and stages[-1][1]+1==start:
                    stages[-1][1] = end
                else:
                    stages.append([start,end,branch])
        spans = stages
    return [[a,b,list(p),list(r)] for a,b,(p,r) in spans]


def inspect(doc,k,item,windows):
    spec = doc["spec"]
    g = 1<<doc["bits"]
    budget = g*F(doc["real"])*(1+F(spec["tolerance"]))
    sys = ops["system"](spec)
    world = c["marg"]["start"](doc,sys)
    check(item["source"]==token(dict(key=k,spec=spec,bits=doc["bits"])) and item["key"]==k
          and item["features"]==c["descriptor"](world[5]),"task or feature")
    costs = {}
    def miss(z):
        key = tuple(z)
        if key not in costs:
            B,t,base,columns = sys
            h = len(t)
            x = [g*r for r in base]
            for i,v in enumerate(z):
                for j,a in enumerate(columns[i]):
                    x[j] += v*a
            check(x[h:]==z,"coordinate table")
            costs[key] = ops["physical"](spec,sys,doc["bits"],x)
        return int(costs[key]>budget)
    for i,mode in enumerate(MODES):
        template = c["templates"](doc,world,mode)
        pieces = intervals(template,windows[i])
        check(pieces==item["intervals"][i],"unreported candidate change "+k)
        truth = []
        for start,end,z,r in pieces:
            first,second = miss(z),miss(r)
            cost = first+first*second
            if truth and truth[-1][1]+1==start and truth[-1][2]==cost:
                truth[-1][1]=end
            else:
                truth.append([start,end,cost])
        check(truth==item["loss"][i],"wrong target losses")
    check(item["prices"]==[[list(z),price] for z,price in sorted(costs.items())],"price table")
    check(sum(map(len,item["intervals"]))<=item["cells"]<=sum(b-a+1 for w in windows for a,b in w),
          "invalid visitation count")
    return len(costs)


def levels(rows,options):
    """All distinct loss responses on this side, with superfluous cuts allowed."""
    result = []
    for g,lo,hi in options:
        ticks = sorted({lo}|{a for r in rows for a,b,z in r["loss"][g] if lo<a<=hi})
        columns = []
        for r in rows:
            source = r["loss"][g]
            starts = [a for a,b,z in source]
            values = []
            for tick in ticks:
                j = bisect_right(starts,tick)-1
                check(j>=0 and source[j][1]>=tick,"unpriced window")
                values.append(source[j][2])
            columns.append(values)
        result.extend(zip(*columns))
    return np.array(result,dtype=np.int32)


def achieved(weight,rows,model,fixed):
    """Check membership of a reported extremizer separately from its cost."""
    def matches(pair,segments):
        name,tick = pair
        return type(tick) is int and any(name==MODES[g] and a<=tick<=b for g,a,b in segments)
    low,high = weight["low"],weight["high"]
    feat,t = weight["feature"],weight["threshold"]
    check(weight["unit"]==model["unit"],"tick resolution")
    if feat is None:
        check(t is None and low==high and matches(low,model["best_fixed"] if fixed else model["fixed"]),
              "constant was suboptimal")
    else:
        check(not fixed and type(t) is int and any(s["feature"]==feat and s["cut"][0]<=t<=s["cut"][1]
              and matches(low,s["low"]) and matches(high,s["high"]) for s in model["boxes"]),
              "action outside optimal set")
    counts = []
    for r in rows:
        name,tick = low if feat is None or r["features"][feat]<=t else high
        y, = [z for a,b,z in r["loss"][MODES.index(name)] if a<=tick<=b]
        counts.append(y)
    return sum(counts)


def extremes(rows,model,fixed):
    values = []
    if fixed or model["fixed"]:
        scores = levels(rows,model["best_fixed"]).sum(1)
        values.extend([int(scores.min()),int(scores.max())])
    for group in ([] if fixed else model["boxes"]):
        key = group["feature"]
        seq = sorted(rows,key=lambda r:r["features"][key])
        a,b = group["cut"]
        n = len(rows)
        left = levels(seq,group["low"]).cumsum(1)
        right = levels(seq[::-1],group["high"]).cumsum(1)
        feature = [r["features"][key] for r in seq]
        for i in range(n+1):
            l = a if i==0 else max(a,feature[i-1])
            h = b if i==n else min(b,feature[i]-1)
            if l<=h:
                for func in (np.min,np.max):
                    x = 0 if i==0 else int(func(left[:,i-1]))
                    y = 0 if i==n else int(func(right[:,n-i-1]))
                    values.append(x+y)
    return min(values),max(values)


def examine(rows,model,report,fixed=False):
    expected = extremes(rows,model,fixed)
    for key,price in zip(("minimum","maximum"),expected,strict=True):
        item = report[key]
        check(achieved(item["weights"],rows,model,fixed)==item["cost"]==price,"unattained range")
    return list(expected)


def run(root,timing,source,proofs,audit,reference,receipts,scores):
    model = read(source)
    check(read(proofs)["signature"]==token(model),"uncertified training regions")
    cert = read(audit)
    seed = cert["seed"]
    old = read(scores)
    check(old["audit"]==token(cert),"nonprimary scores")
    keys = list(ops["keys"](seed=="geometry-fixture"))
    for p in root,timing:
        check({f.stem for f in (p/"ties").glob("*.json")}==set(keys),"target coverage")
    receipts.mkdir(exist_ok=True,parents=True)
    rows = []
    count = 0
    for j,k in enumerate(keys,1):
        item,tm = q["reader"]["pull"](root,timing,"ties",k)
        q["reader"]["timer"](tm["compute"])
        ref = read(reference/"reference"/(k+".json"))["proof"]
        check(ref["spec"]==ops["regenerate"](seed,k),"operator changed")
        path = receipts/(k+".json")
        signature = token([ref,item,model["windows"]])
        if not path.exists():
            costs = inspect(ref,k,item,model["windows"])
            with path.open("xb") as output:
                output.write(raw(dict(check=signature,charged=costs)))
        seen = read(path)
        check(seen["check"]==signature,"stale proof")
        count+=seen["charged"]
        rows.append(item)
        if j%24==0:
            print("verified",j,flush=True)
    report = read(root/"tie-groups.json")
    check(report["seed"]==seed and report["registry"]==token(cert) and report["models"]==token(model)
          and report["cases"]==token(rows),"unbound report")
    summary = {}
    for label in ("ray","moment","ray-shift","moment-shift","total"):
        fam,_,tag=label.partition("-")
        group=[r for r in rows if label=="total" or
               r["key"].split("-")[0]==fam and (not tag or r["key"].split("-")[-1]==tag)]
        d=report["groups"][label]
        check(len(group)==d["n"],"target size")
        results = [examine(group,x,y) for x,y in zip(model["models"],d["bounds"],strict=True)]
        fixed = examine(group,model["models"][-1],d["fixed"],True)
        lo,hi = results[-1]
        check((hi<fixed[0])==d["all_beat_every_fixed"] and (lo<fixed[0])==d["some_beat_every_fixed"]
              and (hi<min(u for u,v in results[:-1]))==d["uniform_over_stages"],"boundary decision")
        results.append(fixed)
        guides = q["registry"]()
        for i,name in enumerate(("after-216","after-432","after-624","learned","fixed")):
            val = old["groups"][label]["agents"][name]["loss"]
            check(achieved(guides[name],group,model["models"][min(i,3)],i==4)==val,
                  "canonical charge differs")
            check(results[i][0]<=val<=results[i][1],"canonical value outside range")
        summary[label] = results
        print(label,results,flush=True)
    return dict(verified=len(rows),trials=count,groups=summary,root=token(report))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("root","timing","audit","reference","receipts","scores","out"):
        p.add_argument("--"+name,type=Path,required=True)
    for name,k in (("source","optima"),("proofs","optima-check")):
        p.add_argument("--"+name,type=Path,default=Path("results/centering",k+".json"))
    args=vars(p.parse_args())
    dest=args.pop("out")
    data=run(**args)
    with dest.open("xb") as f:
        f.write(raw(data))
    print("extra prices",data["trials"])
