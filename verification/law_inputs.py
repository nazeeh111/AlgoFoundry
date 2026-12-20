"""Additional contamination check for the homogeneous rule inputs.

Two nonzero rational six-tuples on the same line differ only by a scale.
This is stricter than excluding identical ten-score profiles.
"""
from collections import Counter
from fractions import Fraction
from math import gcd,lcm
from pathlib import Path
import argparse
import gzip
import json


def line(items):
    if len(items)!=6:
        raise ValueError("expected six expression inputs")
    values=[Fraction(x) for x in items]
    common=lcm(*(x.denominator for x in values))
    v=[int(x*common) for x in values]
    factor=gcd(*v)
    if not factor:
        raise ValueError("zero input")
    if next(x for x in v if x)<0:
        factor=-factor
    return tuple(x//factor for x in v)


def inspect(source,output):
    known=[tuple(row["coefficients"][:6]) for row in json.loads(source.read_bytes())["items"]]
    training=set(map(line,known))
    cases=sorted(output.glob("*-*.json.gz"))
    counts=Counter()
    by_family={}
    all_inputs=[]
    for f in cases:
        d=json.loads(gzip.decompress(f.read_bytes()))
        family=d["tag"].rsplit("-",1)[0]
        group=by_family.setdefault(family,Counter())
        for p in d["results"]["final"]["predictions"]:
            group[p["pattern"]]+=1
            counts[p["pattern"]]+=1
            all_inputs.append(tuple(p["inputs"]))
    directions=set(map(line,all_inputs))
    if len(cases)!=114 or len(training)!=160 or directions & training:
        raise ValueError("missing cases or proportional training input")
    return dict(tasks=len(cases),training_lines=len(training),calls=len(all_inputs),
                distinct=len(set(all_inputs)),distinct_lines=len(directions),
                common_lines=len(training & directions),patterns=counts,by_family=by_family)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    answer=inspect(Path("results/laws/profiles.json"),Path("results/law-output"))
    path=Path("results/law-inputs.json")
    if args.create:
        with path.open("x") as f:
            f.write(json.dumps(answer,indent=2,sort_keys=True)+"\n")
    if json.loads(path.read_bytes())!=answer:
        raise ValueError("different formula inputs")
    print(answer["tasks"],"tasks,",answer["calls"],"calls,",answer["distinct_lines"],
          "directions, none proportional to a training tuple")
