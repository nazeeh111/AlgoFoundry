"""Matched sign-classification benchmark on the earlier workloads and large integers."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import process_time_ns
import json
import platform
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from algofoundry.routed_replay import load
from algofoundry.routed_signs import Trees, BASE, load as load_trees
from bench.replay_cost import kernels, series, TRIALS
from bench.routed_train import pack

ROOT = Path("results/routed")
RECORD = ROOT/"sign-cost.json"


def greedy(data):
    """Split to maximize the number of separated pairs with different labels."""
    planes = data["planes"]
    labels = data["classes"]
    tests = []
    for a,b,c in planes:
        parts = [0,0,0]
        for j,(t,u,v) in enumerate(data["examples"]):
            score = a*t+b*u+c*v
            parts[1+(score>0)-(score<0)] |= 1 << j
        tests.append(parts)
    counts = [sum(1<<i for i,q in enumerate(labels) if q == z) for z in range(26)]
    nodes = {}
    def pairs(mask):
        return mask.bit_count()**2-sum((mask&s).bit_count()**2 for s in counts)
    def build(mask):
        if not mask:
            return -1,0
        if not pairs(mask):
            answer = labels[mask.bit_length()-1]
            return (answer if answer < 25 else -1),0
        def score(j):
            sizes = [u & mask for u in tests[j]]
            return sum(pairs(u) for u in sizes), max(u.bit_count() for u in sizes), j
        j = min((i for i,test in enumerate(tests) if all(mask & u != mask for u in test)),key=score)
        children,depths = zip(*(build(mask & u) for u in tests[j]))
        row = (*planes[j],*children)
        return nodes.setdefault(row, BASE+len(nodes)), 1+max(depths)
    root, depth = build((1<<len(labels))-1)
    return Trees(root,(),tuple(nodes)), depth


def inputs(history):
    yield from series(history)
    base = [g[0] for g in history["groups"]]
    # Large common factors preserve every comparison. Each task is still exact.
    big = [[tuple(x*((1<<512)+2*j+17*k) for x in v) for j,v in enumerate(base)] for k in range(8)]
    yield "scaled", big


def benchmark(measure):
    machine = load()
    fast = load_trees()
    history = json.loads(zlib.decompress((ROOT/"replay.zlib").read_bytes()))
    trace = json.loads((ROOT/"signs.json").read_bytes())
    greedy_tree, depth = greedy(trace)
    for point, expected in zip(trace["examples"],trace["classes"],strict=True):
        try:
            prediction = greedy_tree.column(point)
        except ValueError:
            prediction = 25
        require(prediction == expected, "wrong greedy label")
    programs, _, _, _ = kernels(machine, history)

    def step(state,triple):
        index = fast.advance(state,triple)
        return index, machine.outputs[index]

    def pipeline(kind,classify):
        start, after = programs[kind]
        def transition(state,triple):
            return after(state,classify(triple))
        return start, transition

    methods = {
        "set_cached":pipeline("cached", machine.column),
        "set_table":pipeline("compiled", machine.column),
        "greedy_table":pipeline("compiled", greedy_tree.column),
        "tree_direct":pipeline("direct", fast.column),
        "tree_cached":pipeline("cached", fast.column),
        "tree_table":pipeline("compiled", fast.column),
        "fused":(0, step),
    }
    workloads, timings = {}, {}
    earlier = json.loads((ROOT/"replay-cost.json").read_bytes())["meta"]["workload"]
    for name,courses in inputs(history):
        packed = []
        for tasks in courses:
            group = []
            state = 0
            for task in tasks:
                j = machine.column(task)
                state = machine.transitions[state][j]
                group.append((task,j,machine.observe(state)))
            packed.append(group)
        workloads[name] = [len(packed), sum(map(len,packed)), sha256(pack(packed)).hexdigest()]
        if name != "scaled":
            require(workloads[name] == earlier[name], "workload drift")

        def run(method):
            seed, advance = methods[method]
            for examples in packed:
                current = seed
                for v,_,expected in examples:
                    current, answer = advance(current, v)
                    if expected != answer:
                        raise ArithmeticError((name,method,v))

        for key in methods:
            run(key)
        if measure:
            samples = {key:[] for key in methods}
            for r in range(TRIALS):
                k = r % len(methods)
                keys = list(methods)
                order = keys[k:]+keys[:k]
                for key in order[::-1] if r%2 else order:
                    clock = process_time_ns()
                    run(key)
                    samples[key].append(process_time_ns()-clock)
            timings[name] = samples
    return dict(workloads=workloads, greedy_depth=depth, greedy_nodes=len(greedy_tree.nodes),
                methods=list(methods), trials=TRIALS),timings


def summarize(record):
    meta = record["meta"]
    require(set(meta["workloads"]) == set(record["samples"]), "sample roster")
    medians = {}
    for name,(_,steps,_) in meta["workloads"].items():
        values = record["samples"][name]
        require(set(values) == set(meta["methods"]) and
                all(len(t) == TRIALS and all(type(x) is int and x > 0 for x in t) for t in values.values()),
                "sample shape")
        medians[name] = [round(median(values[k])/(steps*1000),3) for k in meta["methods"]]
    return medians


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--measure",action="store_true")
    mode.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not RECORD.exists(),"existing timing record")
    meta,samples = benchmark(args.record or args.measure)
    if samples:
        result = dict(meta=meta,samples=samples,python=platform.python_version(),arch=platform.machine())
        if args.record:
            with RECORD.open("xb") as out:
                out.write(pack(result))
    else:
        result = json.loads(RECORD.read_bytes())
        require(pack(result["meta"]) == pack(meta), "workload changed")
    print("greedy",meta["greedy_nodes"],"nodes",meta["greedy_depth"],"comparisons")
    print("process microseconds per arrival",*meta["methods"])
    for name,values in sorted(summarize(result).items()):
        print(name,*values)
