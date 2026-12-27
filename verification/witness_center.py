"""Check the one-witness control using monotonicity and binary search."""
from argparse import ArgumentParser
from bisect import bisect_left
from fractions import Fraction as F
from pathlib import Path
import runpy

v = runpy.run_path(str(Path(__file__).with_name("center_fit.py")))
c = v["c"]
read,check,token,raw = (c[k] for k in ("read","check","token","raw"))
UNIT = v["UNIT"]


def interval(doc,root,kind,witness):
    axes,means,_ = c["templates"](doc,root,kind)
    given = witness[-len(axes):]
    path = []
    domain = range(2*UNIT+1)
    first,last = domain[0],domain[-1]
    for j,(coord,(a,d)) in enumerate(zip(axes,means,strict=True)):
        x,b = c["line"](a,path)
        def index(t):
            m = F(x+b*t,d)
            n = round(m) if j+1==len(axes) else m.__floor__()
            return -n if b<0 else n
        z = given[coord]
        l,r = z-int(j+1<len(axes)),z
        if b<0:
            l,r = -r,-l
        first = max(first,bisect_left(domain,l,key=index))
        last = min(last,bisect_left(domain,r+1,key=index)-1)
        if first>last:
            return None
        path.append(z)
    return [first,last]


def events(span):
    if span is None:
        return [(0,1)]
    a,b = span
    return ([(0,1),(a,-1)] if a else [])+([(b+1,1)] if b<2*UNIT else [])


def verify(result,traces,clock):
    check(token(result)==clock["check"],"clock signature")
    pairs = []
    features = []
    prices = []
    names = v["known_keys"]()
    for name,row,trace in zip(names,result["spans"],traces,strict=True):
        doc,system = c["proof"](name)
        state = c["marg"]["start"](doc,system)
        witness = v["solution"](name,doc)
        series = [interval(doc,state,kind,witness) for kind in v["CHARTS"]]
        desc = c["descriptor"](state[5])
        check(row==dict(features=desc,key=name,unit=UNIT,intervals=series)
              and trace["key"]==name and trace["features"]==desc,"witness membership")
        pairs.append([events(s) for s in series])
        features.append(desc)
        prices.append(v["measure"](trace,doc,system))
        if len(pairs)%48==0:
            print("verified",len(pairs),flush=True)
    best = v["minimize"](pairs,features,"conditional")
    base = v["minimize"](pairs,features,"fixed")
    check(best["floor"]==result["missed"] and best["weights"]==result["weights"]
          and base["weights"]==result["fixed"] and best["alternatives"]==result["alternatives"],
          "incorrect witness learner")
    summary = {}
    for tag in ("weights","fixed"):
        data,loss = v["deployed"](traces,prices,result[tag])
        summary[tag] = dict(groups=data,failures=loss)
    return dict(missed=best["floor"],fixed_missed=base["floor"],price_table=token(prices),
                unavailable=sum(not any(q["intervals"]) for q in result["spans"]),
                development=summary)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True)
    p.add_argument("--traces",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    data = verify(read(args.model),read(args.traces),read(args.timing))
    with args.out.open("xb") as f:
        f.write(raw(data))
    print("witness misses",data["missed"],"development",data["development"]["weights"]["groups"]["total"])
