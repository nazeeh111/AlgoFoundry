"""Falsification study. Change tie resolution, preserving every margin and example.

A signed coordinate permutation is orthogonal. Training on the transformed
differences therefore changes only the secondary lexicographic priority when
viewed in the original coordinates. Keep input columns in the original order.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.routed_replay import load
from bench.routed_train import pack
from bench.routed_replay import explore, minimize
from bench.routed_signs import arrange, optimize, REJECT

DEST = Path("results/routed/sign-ties.json")
EXTRAS = [(5,4,3,2,1),(-5,-4,-3,-2,-1),(1,2,5,3,4),(2,3,4,5,1),
          (4,5,1,2,3),(3,1,2,5,4),(5,2,1,4,3)]


def shapes(rows,unique):
    """Two classification problems coincide if they induce the same partition."""
    ids = []
    for row in rows:
        seen = {}
        pattern = tuple(seen.setdefault(v,len(seen)) for v in row)
        ids.append(unique.setdefault(pattern,len(unique)))
    return ids


def changes(rows, costs):
    counts = Counter(costs[i]-costs[j] for i,row in enumerate(rows) for j in row)
    return sorted(counts.items())


def permutations():
    return list(product(*[(i,-i) for i in range(1,6)])) + EXTRAS


def study():
    learner = load()
    codes = list(product((-1,0,1),repeat=5))
    codebook = {v:i for i,v in enumerate(codes)}
    unique, control = {}, {}
    trials = []
    for order in permutations():
        def oriented(key):
            v = codes[key]
            return codebook[tuple((1 if k>0 else -1)*v[abs(k)-1] for k in order)]
        tasks = [tuple(sorted(map(oriented,row))) for row in learner.alphabet]
        entries, successors, fits = explore(tasks)
        table, _ = minimize(successors,[w for _,w in entries])
        steps = table["transitions"]
        if not trials:
            require(tuple(map(tuple,steps)) == learner.transitions, "different reference")
            supports = list(dict.fromkeys(m for m,_ in entries))
            vocab = sorted(set().union(*tasks))
            inputs = [sum(1 << vocab.index(c) for c in row) for row in tasks]
            # A passive accumulator carries the comparison union without learning.
            address = {mask:i for i,mask in enumerate(supports)}
            passive = [[address[m|d] for d in inputs] for m in supports]
            control["support"] = passive, shapes(passive,unique)
            control["uncompressed"] = successors, shapes(successors,unique)
        trials.append((order,len(entries),len(fits),steps,shapes(steps,unique)))
    planes,cells = arrange()
    report = json.loads(Path("results/routed/signs.json").read_bytes())
    require(pack(list(cells.values())) == pack(report["examples"]), "face order changed")
    tasks = [(*pattern, None) for pattern in unique]
    costs = optimize(planes,cells,report["classes"],tasks,{"all":(0,len(tasks))})["all"]
    output = {"distinct":len(unique), "variants":[], "controls":{}}
    for name,(steps,indices) in control.items():
        values = [costs[k] for k in indices]
        output["controls"][name] = [values, changes(steps,values)]
    for order, raw, fits, steps, indices in trials:
        values = [costs[k] for k in indices]
        out = dict(order=order, pairs=raw, fits=fits, depth=values,
                   changes=changes(steps,values), edges=sha256(pack(steps)).hexdigest())
        output["variants"].append(out)
    return output


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not DEST.exists(), "existing tie analysis")
    result = study()
    data = pack(result)
    if args.record:
        with DEST.open("xb") as out:
            out.write(data)
    require(data == DEST.read_bytes(),"sensitivity report differs")
    print("updated orders",len(result["variants"]),"distinct partitions",result["distinct"])
    for row in result["variants"]:
        if row["changes"][0][0] < 0:
            print("increase", row["order"], row["changes"])
    for name,(_,counts) in result["controls"].items():
        print(name,counts)
    print(len(data),sha256(data).hexdigest())
