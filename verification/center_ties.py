"""Independently enumerate all optimal gate gaps and parameter intervals."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
import numpy as np

v = runpy.run_path(str(Path(__file__).with_name("center_fit.py")))
read,raw,check,token = (v[k] for k in ("read","raw","check","token"))
UNIT = v["UNIT"]


def reconstruct(features,events,unit=UNIT):
    # Sweep each tick in tie order. Both sides accumulate independently.
    M,actions,widths = v["sweeps"](events,[0,1],unit)
    # Recover an action's endpoints from the underlying event grid.
    ranges = {}
    for g in range(2):
        endpoints = sorted({0,2*unit+1}|{p for ev in events for p,_ in ev[g]})
        for a,b in zip(endpoints,endpoints[1:]):
            t = min(max(a,unit),b-1)
            ranges[v["CHARTS"][g],t] = (g,a,b-1)
    check(len(ranges)==len(actions),"different intervals")
    table = [ranges[tuple(a)] for a in actions]
    check(all(b-a+1==w for (_,a,b),w in zip(table,widths,strict=True)),"missing tick")
    def winners(vec):
        out = []
        for g,lo,hi in sorted(table[i] for i in np.flatnonzero(vec==vec.min())):
            if out and out[-1][0]==g and lo==out[-1][-1]+1:
                out[-1][-1]=hi
            else:
                out.append([g,lo,hi])
        return out
    n = len(features)
    fixed = M.sum(1)
    bound = int(fixed.min())
    baseline = winners(fixed)
    splits = []
    for col in v["SENSORS"]:
        values,ids = zip(*sorted((row[col],j) for j,row in enumerate(features)))
        left = M[:,ids].cumsum(1,dtype=np.int32)
        right = M[:,ids[::-1]].cumsum(1,dtype=np.int32)
        costs = left.min(0)[:-1]+right.min(0)[-2::-1]
        for k in np.flatnonzero(costs<=bound):
            j=int(k)
            if values[j]==values[j+1] or costs[j]>bound:
                continue
            if costs[j]<bound:
                splits=[]
                bound=int(costs[j])
            splits.append(dict(feature=col,size=j+1,cut=[values[j],values[j+1]-1],
                                low=winners(left[:,j]),high=winners(right[:,n-j-2])))
    def cardinality(records):
        return sum(b+1-a for _,a,b in records)
    constant = baseline if bound==fixed.min() else []
    encoding = lengths = cardinality(constant)
    for split in splits:
        product = cardinality(split["low"])*cardinality(split["high"])
        encoding += product
        lengths += product*(1+split["cut"][1]-split["cut"][0])
    return dict(n=n,unit=unit,loss=bound,midpoints=encoding,all_cuts=lengths,
                best_fixed=baseline,fixed=constant,fixed_loss=int(fixed.min()),boxes=splits)


def run(source,root):
    check0 = read(root/"check.json")
    data = read(source)
    check(data["source"]==token(check0),"different evidence")
    records = read(root/"traces.json")
    check(token(records)==check0["traces"],"trace inventory")
    prices = [v["measure"](r,*v["c"]["proof"](r["key"])) for r in records]
    check(token(prices)==check0["price_table"],"pricing")
    events = []
    rows = []
    for item,table in zip(records,prices,strict=True):
        flags = [k>item["limit"] for k in table]
        events.append([list(v["segments"](item,flags,g)) for g in range(2)])
        rows.append(item["features"])
    original = check0["training"]["conditional"]
    summary = []
    mask = np.zeros((2,2*UNIT+1),dtype=bool)
    for proof,actual in zip(original,data["models"],strict=True):
        n = proof["n"]
        z = reconstruct(rows[:n],events[:n])
        check(actual==z and z["loss"]==proof["minimum"],"nonoptimal or incomplete tie list")
        for group in [z["best_fixed"]]+[q[k] for q in z["boxes"] for k in ("low","high")]:
            for i,a,b in group:
                mask[i,a:b+1] = True
        summary.append(dict(n=n,loss=z["loss"],gaps=len(z["boxes"]),midpoints=z["midpoints"],
                            all_cuts=z["all_cuts"]))
    seen = np.zeros_like(mask)
    for i,windows in enumerate(data["windows"]):
        for a,b in windows:
            check(0<=a<=b<=2*UNIT and not seen[i,a:b+1].any(),"window")
            seen[i,a:b+1] = True
    check(np.array_equal(mask,seen),"different union")
    return dict(summary=summary,ticks=int(seen.sum()),signature=token(data))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    p.add_argument("--source",type=Path,default=Path("results/centering/optima.json"))
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=run(a.source,a.root)
    with a.out.open("xb") as f:
        f.write(raw(result))
    print(result)
