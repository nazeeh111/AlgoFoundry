"""Freeze previously considered constraints, before any transfer experiment."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations_with_replacement, product
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from bench.quiet_targets import FAMILIES, generate, directions
from bench.quiet_fit import source
from bench.routed_train import pack
from verification.quiet_worlds import addresses, opposing
from tools.quiet_lock import EXPOSED


def code(d):
    return sum((x+1)*3**(5-i) for i,x in enumerate(d))


def earlier_arrays(events,period=None):
    # The earlier additive suite has no additional private labels.
    # Keep a conservative inventory even for ambiguous arithmetic tasks.
    emission = defaultdict(set)
    sources = [s for s in range(1,1<<len(events)) if s.bit_count()<=3]
    for s in sources:
        choices = [a for i,a in enumerate(events) if s>>i&1]
        for signs in product(*choices):
            value = sum(signs)
            if period:
                value %= period
            if value:
                emission[value].add(s)
    marks = defaultdict(set)
    for possible in emission.values():
        features = tuple(int(any(s%2==flag and s.bit_count()==size for s in possible))
                         for size in (1,2,3) for flag in (1,0))
        for s in possible:
            marks[s].add(features)
    return {tuple(a-b for a,b in zip(x,y,strict=True))
            for i in sources for j in sources if i&1 and not i&j and (i|j).bit_count()<=4
            for x in marks[i] for y in marks[j]}


def inventory():
    data = defaultdict(set)
    def add(section,ds):
        key = tuple(sorted({code(d) for d in ds}))
        if key:
            data[section].add(key)
    for _,block in source():
        for _,ds in block:
            add("training",ds)
    fixtures = [[(2,11),(4,7),(8,13)],[(2,3)],[(2,7)],[(2,11),(4,5),(8,15)],
                [(2,7,11)],[(14,3,5)],[(2,3),(4,5)],[(2,11),(4,5),(8,)]]
    for groups in fixtures:
        add("fixtures",directions(dict(key=("toy",4,0),groups=groups)))
    for groups in ([(2,6,7),(8,11)],[(2,6,7),(8,11),(16,17)]):
        add("fixtures",directions(dict(key=("toy",5,0),groups=groups)))
    for family in FAMILIES:
        add("fixtures",directions(generate("public-generator-fixture",(family,9,2))))
    add("fixtures",directions(generate("public-generator-fixture",("drop",9,2),nested=False)))
    def add_world(n,options):
        add("bounds",directions(dict(key=("bound",n,0),groups=list(options.values()))))
    for n in range(5,10):
        for k in range(2,n-2):
            for _,options,_,_ in addresses(n,k):
                add_world(n,options)
            for t in range(1,1+k//2):
                add_world(n,next(opposing(n,k,t))[1])
            if n==2*k:
                add_world(n,next(opposing(n,k,1,compact=True))[1])
    for v in json.loads(Path("results/routed/signs.json").read_bytes())["examples"]:
        add("arithmetic",earlier_arrays([(-a,a) for a in v]))
    for target in range(1,5):
        for k in (1,2,3):
            for other in combinations_with_replacement(range(1,5),k):
                for period in [None,*range(2,13)]:
                    add("arithmetic",earlier_arrays([(-a,a) for a in (target,*other)],period))
    for v in ((10,1,5,8),(13,2,2,3,4),(2,1,4),(2,1)):
        for period in (None,4,10,29):
            add("arithmetic",earlier_arrays([(-a,a) for a in v],period))
    for n in (2,3,4):
        for events in product(((0,1),(-1,1,2),(3,-5)),repeat=n):
            for period in (None,5,8,17):
                add("arithmetic",earlier_arrays(events,period))
    for n in (2,3,8):
        add("arithmetic",earlier_arrays([(-n,n)]+[(-1,1)]*(n-1),2*n+1))
    return {name:sorted(rows) for name,rows in data.items()}


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    records = inventory()
    if args.record:
        with EXPOSED.open("xb") as stream:
            stream.write(pack(records))
    require(pack(records)==EXPOSED.read_bytes(),"wrong exposure inventory")
    print({key:len(rows) for key,rows in records.items()})
    print(len(set().union(*records.values())),"distinct exposures",EXPOSED.stat().st_size,"bytes")
