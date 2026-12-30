"""Time an identical sequence of arithmetic comparisons at two integer sizes."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import process_time_ns
import json
import platform
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.routed_signs import load, BASE
from bench.routed_sign_cost import inputs, ROOT
from bench.routed_train import pack

FILE = ROOT/"sign-scale.json"
REPEATS = 20
TRIALS = 12


def prepare():
    graph = load()
    log = json.loads(zlib.decompress((ROOT/"replay.zlib").read_bytes()))
    large = dict(inputs(log))["scaled"]
    small = [[tuple(g[0]) for g in log["groups"]] for _ in large]
    def trace(courses):
        operations, paths = [], []
        for series in courses:
            for j,(t,u,v) in enumerate(series):
                node = graph.column_root
                while node >= BASE:
                    a,b,c,low,eq,high = graph.nodes[node-BASE]
                    value = a*t+b*u+c*v
                    sign = (value>0)-(value<0)
                    operations.append((a,b,c,t,u,v,sign))
                    paths.append((node,sign))
                    node = (low,eq,high)[sign+1]
                require(node==j, "unmatched leaf")
                paths.append((node,None))
        return operations, paths
    base, path = trace(small)
    scaled, other = trace(large)
    require(path==other, "changed decisions")
    return [base,scaled], dict(steps=len(base), paths=sha256(pack(path)).hexdigest(),
                                inputs=sha256(pack([small,large])).hexdigest(),
                                repeat=REPEATS, trials=TRIALS)


def run(operations):
    for _ in range(REPEATS):
        for a,b,c,t,u,v,expected in operations:
            value = a*t+b*u+c*v
            if (value>0)-(value<0) != expected:
                raise ArithmeticError("incorrect sign")


def measure(groups):
    samples = [[],[]]
    for j in range(TRIALS):
        for i in (j%2, 1-j%2):
            before = process_time_ns()
            run(groups[i])
            samples[i].append(process_time_ns()-before)
    return samples


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    options = p.add_mutually_exclusive_group()
    options.add_argument("--record",action="store_true")
    options.add_argument("--measure",action="store_true")
    args = p.parse_args()
    if args.record:
        require(not FILE.exists(), "existing run")
    groups,meta = prepare()
    for group in groups:
        run(group)
    if args.record or args.measure:
        data = dict(meta=meta,python=platform.python_version(),arch=platform.machine(),
                    raw=measure(groups))
        if args.record:
            with FILE.open("xb") as dest:
                dest.write(pack(data))
    else:
        data = json.loads(FILE.read_bytes())
    raw = data["raw"]
    require(meta==data["meta"] and len(raw)==2 and all(
        len(group)==TRIALS and all(type(t) is int and t>0 for t in group) for group in raw),
        "invalid scale study")
    print(meta)
    print("Process ns per checked sign, small and scaled",
          *(round(median(x)/(REPEATS*meta["steps"]),2) for x in raw))
