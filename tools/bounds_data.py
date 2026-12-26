"""Export exact physical responses and a contested subset of the source log.

Run as python -m tools.bounds_data --out build/bounds.js. The browser
recomputes the signed costs, the intervals and the firing of every rule.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from math import lcm,gcd
from pathlib import Path
import json

from algofoundry.completion import alternate
from algofoundry.convex import require,SENSORS
from algofoundry.rounding import nearest
from algofoundry.screen import measure,secants,canonical,evidence
from algofoundry.train_correction import prepare,read


def physical(t,path):
    state,steps=t.schedule
    spec=t.opt.spec
    a=[t.gain*k for k in spec.base]
    for step,bit in zip(steps[:-1],path,strict=True):
        z=step.options(state)[bit]
        state=step.child(state,z)
        a=[x+z*b for x,b in zip(a,spec.columns[step.label],strict=True)]
    v=steps[-1]
    value=F(state[0],v.den)
    jump=nearest(state[0],v.den)-value
    # One integer unit of the horizontal axis is 0.01 of a displacement.
    return [(w*(x+value*y),w*y*jump/100) for x,y,w in
            zip(a,spec.columns[v.label],spec.weights,strict=True)]


def pair(tasks):
    root=Path("results/measurement-model")
    proof=read(root/"proof.json")
    checked=read(root/"checked.json")
    out=[]
    for row,winner in zip(proof["direct"],checked["witnesses"],strict=True):
        key=row["task"]
        code=row["path"]
        require((key,code)==(winner["task"],winner["path"]),"wrong location")
        t=prepare(tasks[key])
        path=tuple(map(int,code))
        inputs=measure(t,path)
        low,high=row["range"]
        require(low==row["price"],"actual price not at lower end")
        values=[F(a,inputs.unit) for a in inputs.values]
        original=physical(t,path)
        # Interpolation of the two responses then attains every
        # integer price in the allowed interval.
        atoms=alternate(values,high,t.opt.real*t.gain)
        other=[(-int(k)*F(w),F(w)) for k,w in atoms]
        scale=lcm(*(q.denominator for curve in (original,other) for item in curve for q in item))
        def encode(curve):
            return [[str(int(q*scale)) for q in item] for item in curve]
        for curve,end in [(original,low),(other,high)]:
            def value(x):
                return sum(abs(a+x*b) for a,b in curve)
            require(value(100)==end,"incorrect endpoint")
            require([(value(a)+value(b))/2 for a,b in SENSORS]==values,"probe mismatch")
        out.append(dict(**winner,low=low,high=high,limit=inputs.limit,scale=str(scale),
                        original=encode(original),alternate=encode(other),example=row["alternative_cost"]))
    return out


def examples(tasks):
    selected=[]
    stages=[]
    unanimous=[]
    pool=canonical()
    cache={}
    size=0
    for j in range(1,6):
        same=[0,0]
        info=read(f"results/correction/fits/continuous/stage-{j}.json")
        for update in info["updates"]:
            for key,records in update["new"].items():
                if key not in cache:
                    cache[key]=prepare(tasks[key])
                t=cache[key]
                for entry in records:
                    p=entry["path"]
                    path=tuple(map(int,p))
                    obs=measure(t,path)
                    actual=t.submit(path)
                    require(entry["cost"]==actual.cost,"price mismatch")
                    size+=1
                    successful=actual.success
                    # A unanimous outcome is identical under every
                    # nonnegative mixture and every nonempty subset.
                    if all(evidence(row,obs) for row in pool if (row[-1]<0)==successful):
                        same[int(successful)]+=1
                        continue
                    # Linear forms all preserve a change of origin.
                    # Subtract the integer threshold before storing.
                    v=[x-obs.limit*obs.unit for x in obs.values]+[obs.unit]
                    g=gcd(*v)
                    selected.append([j,key,p,actual.cost,obs.limit,*[str(x//g) for x in v]])
        stages.append(dict(n=size,
            pair=read(f"results/blend/stage-{j}.json")["model"]["coefficients"],
            sparse=read(f"results/screen/fits/stage-{j}-k2.json")["model"]["coefficients"],
            single=read(f"results/screen/fits/stage-{j}-k1.json")["model"]["coefficients"]))
        unanimous.append(same)
    require(sum(map(sum,unanimous))+len(selected)==size==2160,"cohort mismatch")
    return dict(cases=selected,stages=stages,unanimous=unanimous)


def build():
    tasks={r["key"]:r for r in read("results/correction-inputs.json")}
    result=dict(pair=pair(tasks),probes=SENSORS,menu=canonical(),simple=secants(),**examples(tasks))
    return "globalThis.priceEvidence="+json.dumps(result,separators=(",",":"),sort_keys=True)+";\n"


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    out=p.parse_args().out
    text=build()
    if out.exists():
        require(text==out.read_text(),"changed export")
    else:
        with out.open("x") as file:
            file.write(text)
    print(len(text),"bytes")
