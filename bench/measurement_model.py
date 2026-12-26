"""Replace the retained observation bits by convex readouts where possible.

A batch is specified as path identifiers and input geometry only. The
builder checks the resulting prices only for the ambiguous subset. The
independent verifier derives which disclosures are unavoidable.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from math import ceil,floor
from pathlib import Path

from algofoundry.completion import alternate
from algofoundry.convex import compile_bounds,SENSORS
from algofoundry.rounding import nearest
from algofoundry.scan_search import read,save
from algofoundry.screen import measure
from algofoundry.train_correction import prepare,clock,duration
from algofoundry.two_attempts import require


def redact(original):
    return [dict(task=r["task"],geometry=r["geometry"],paths=[p for p,_ in r["observed"]])
            for r in original]


def parity(t,path):
    """Use reduction of the weighted linear form modulo two."""
    spec=t.opt.spec
    def odd(column):
        return sum((w&v)&1 for w,v in zip(spec.weights,column,strict=True))&1
    y,steps=t.schedule
    bit=odd(spec.base)&t.gain
    for step,choice in zip(steps[:-1],path,strict=True):
        k=step.options(y)[choice]
        bit^=odd(spec.columns[step.label])&k
        y=step.child(y,k)
    bit^=odd(spec.columns[steps[-1].label])&nearest(y[0],steps[-1].den)
    return bit


def build(batch):
    program=compile_bounds(SENSORS,100)
    paid=[]
    optional=[]
    probes=0
    for r in batch:
        g=r["geometry"]
        key=r["task"]
        task=prepare(dict(key=key,bits=g["bits"],spec=g["spec"]))
        for code in r["paths"]:
            probes+=1
            path=tuple(map(int,code))
            z=measure(task,path)
            values=[F(v,z.unit) for v in z.values]
            a,b=program.interval(values)
            low,high=ceil(a),floor(b)
            require(low<=high,"no integer in range")
            if low<=z.limit<high:
                # The parity extension may resolve this case. Record
                # the side measurement only when both outcomes remain.
                bit=parity(task,path)
                up=high-((high-bit)%2)
                down=low+((bit-low)%2)
                require(down<=up,"no price with supplied parity")
                still=down<=z.limit<up
                v=task.submit(path)
                require(v.cost%2==bit and low<=v.cost<=high,"unexpected observed price")
                alternate_value=z.limit+1 if v.success else z.limit
                if still and alternate_value%2!=bit:
                    alternate_value+=1 if v.success else -1
                alt=alternate(values,alternate_value,task.gain*task.opt.real)
                paid.append(dict(task=key,path=code,price=v.cost,range=[low,high],
                    alternate=alt,alternative_cost=alternate_value,parity=bit))
                if not still:
                    optional.append([key,code])
    return dict(direct=paid,resolved_by_parity=optional,measurements=probes)


def witnesses(result):
    # Neither certificate includes a digest of unreported prices or labels.
    a,b=[],[]
    for row in result["direct"]:
        a.append({k:v for k,v in row.items() if k!="parity"})
        if [row["task"],row["path"]] not in result["resolved_by_parity"]:
            b.append(row)
    return tuple(dict(direct=x,measurements=result["measurements"]) for x in (a,b))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--timing",required=True,type=Path)
    p.add_argument("--inputs",type=Path,help="already redacted path identifiers")
    args=p.parse_args()
    if args.inputs:
        batch=read(args.inputs)
    else:
        batch=redact(read("results/minimum-log/retained.json"))
    args.out.mkdir(parents=True,exist_ok=False)
    save(args.out/"batch.json",batch)
    mark=clock()
    result=build(batch)
    save(args.timing,duration(mark))
    plain,one_bit=witnesses(result)
    save(args.out/"proof.json",plain)
    save(args.out/"parity.json",one_bit)
    print(result["measurements"],"vectors",len(result["direct"]),"prices",
          len(result["resolved_by_parity"]),"solved by parity")
