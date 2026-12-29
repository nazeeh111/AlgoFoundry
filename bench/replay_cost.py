"""Time matching replay kernels, including a cached baseline and input classification.

The reported execution loop verifies the exact output after every
arrival. Prepared runs take column IDs, raw runs start with triples.
The warm cache is built from all reachable intermediate weight vectors.
"""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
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
from bench.routed_train import pack

COST = Path("results/routed/replay-cost.json")
TRIALS = 9
LENGTH = 384
INITIAL = (0,)*5


def kernels(machine, history):
    codes = sorted(set().union(*machine.alphabet))
    vectors = list(product((-1,0,1), repeat=5))
    deltas = [vectors[i] for i in codes]
    incoming = [sum(1 << codes.index(c) for c in task) for task in machine.alphabet]
    labels, table = machine.outputs, machine.transitions

    def correction(w,d):
        return tuple(a+b for a,b in zip(w,d))

    def score(w,d):
        a,b,c,f,g = w
        i,j,k,u,v = d
        return a*i+b*j+c*k+f*u+g*v

    # Precompute the violations in priority order, with no training
    # history needed in the resulting map. Charge setup separately.
    clock = process_time_ns()
    visited = {INITIAL}
    for _, start, updates in history["fits"]:
        w = tuple(start)
        visited.add(w)
        for k in updates:
            w = correction(w,deltas[k])
            visited.add(w)
    priority = {}
    for w in visited:
        ranked = sorted((score(w,d),k) for k,d in enumerate(deltas))
        priority[w] = [(1 << k, correction(w,deltas[k])) for gap,k in ranked if gap <= 0]
    init = process_time_ns()-clock

    def direct(state,j):
        mask,w = state
        mask |= incoming[j]
        while True:
            best, change = 1, None
            for k,d in enumerate(deltas):
                if mask & (1 << k):
                    gap = score(w,d)
                    if gap < best:
                        best, change = gap, d
            if change is None:
                return (mask,w), w
            w = correction(w,change)

    def cached(state,j):
        mask,w = state
        mask |= incoming[j]
        while True:
            for bit, new in priority[w]:
                if mask & bit:
                    w = new
                    break
            else:
                return (mask,w), w

    def compiled(state,j):
        k = table[state][j]
        return k, labels[k]

    return (dict(direct=((0,INITIAL),direct), cached=((0,INITIAL),cached), compiled=(0,compiled)),
            len(visited), sum(map(len,priority.values())), init)


def series(history):
    peak = json.loads(Path("results/routed/replay-witnesses.json").read_bytes())["maximum"]
    yield "maximum", [peak for _ in range(LENGTH // len(peak))]
    # All 25 task types, including 3:1:1, followed by many repeated arrivals.
    alphabet = [g[0] for g in history["groups"]]
    yield "long", [[alphabet[(11*j+7)%len(alphabet)] for j in range(LENGTH)]]
    # Every reachable old state in the ten-way collision has both probes.
    ten = json.loads(Path("results/routed/replay-witnesses.json").read_bytes())
    yield "forks", [[*h, v] for _ in range(5) for h,_ in ten["histories"] for v in ten["probes"]]


def benchmark(measure):
    data = json.loads(zlib.decompress(Path("results/routed/replay.zlib").read_bytes()))
    machine = load()
    programs, cache_size, entries, init = kernels(machine, data)
    workloads = {}
    timings = {}
    for name,courses in series(data):
        packed = []
        for tasks in courses:
            state = 0
            batch = []
            for v in tasks:
                j = machine.column(v)
                state = machine.transitions[state][j]
                batch.append((v,j,machine.observe(state)))
            packed.append(batch)
        workloads[name] = [len(packed), sum(map(len,packed)), sha256(pack(packed)).hexdigest()]

        def run(method, raw):
            initial, update = programs[method]
            for group in packed:
                current = initial
                for v,j,reference in group:
                    key = machine.column(v) if raw else j
                    current, observed = update(current, key)
                    if observed != reference:
                        raise ArithmeticError((method,v,j,observed,reference))

        selections = [(method,raw) for method in programs for raw in (False,True)]
        for method,raw in selections:
            run(method,raw)
        if measure:
            times = {m+("-raw" if raw else "-columns"): [] for m,raw in selections}
            for i in range(TRIALS):
                k = (i//2) % len(selections)
                roster = selections[k:]+selections[:k]
                for method,raw in roster[::-1] if i%2 else roster:
                    start = process_time_ns()
                    run(method,raw)
                    times[method+("-raw" if raw else "-columns")].append(process_time_ns()-start)
            timings[name] = times
    return dict(trials=TRIALS, workload=workloads, cache_size=cache_size, entries=entries), init, timings


def report(record):
    meta = record["meta"]
    require(set(record["samples"]) == set(meta["workload"]), "wrong workloads")
    print(meta["cache_size"],"cached weights,",meta["entries"],"priority entries, cache preparation ns",
          record["init"])
    for label, (streams,steps,_) in meta["workload"].items():
        times = record["samples"][label]
        require(set(times) == {kind+"-"+form for kind in ("cached","compiled","direct")
                               for form in ("raw","columns")}, "missing measurements")
        require(all(len(v) == TRIALS and all(type(x) is int and x > 0 for x in v)
                    for v in times.values()), "shape")
        medians = {k:round(median(v)/(1000*steps),3) for k,v in sorted(times.items())}
        print(label,streams,steps,"process microseconds per update",medians)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--measure",action="store_true")
    mode.add_argument("--record",action="store_true")
    args = p.parse_args()
    if args.record:
        require(not COST.exists(),"previous observations")
    meta, init, samples = benchmark(args.record or args.measure)
    if samples:
        record = dict(meta=meta, init=init, samples=samples,
                      arch=platform.machine(), python=platform.python_version())
        if args.record:
            with COST.open("xb") as dest:
                dest.write(pack(record))
    else:
        record = json.loads(COST.read_bytes())
        require(pack(meta) == pack(record["meta"]), "different workload")
    report(record)
