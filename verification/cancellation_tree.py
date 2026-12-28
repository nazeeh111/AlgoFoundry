"""Independent full decision trees, including multiplicities and tied program outputs."""
from collections import Counter
from math import gcd
from pathlib import Path
import runpy
import sys

S = runpy.run_path(str(Path(__file__).with_name("cancellation_active.py")))
kit = S["kit"]
require = S["require"]


def population():
    source = [x for j in range(3) for x in kit["contexts"](j)]
    features = [kit["design"](*x, 2) for x in source]
    # Sort distinct observations by (total pulse mass, positive arm).
    values = sorted((x+y, x, y) for x in range(1, 76) for y in range(1, 76) if gcd(x, y) == 1)
    ranks = {(x, y): i for i, (_, x, y) in enumerate(values)}
    scale = [[None]*76 for _ in range(76)]
    for i in range(1, 76):
        for j in range(1, 76):
            g = gcd(i, j)
            scale[i][j] = ranks[i//g, j//g]
    counts = Counter()
    for _, a, b in S["candidates"](features):
        counts[tuple(scale[abs(i)][abs(j)] for i, j in zip(a, b))] += 1
    keys = sorted(counts)
    pulses = [(total, x) for total, x, y in values]
    return list(zip(*keys)), [counts[k] for k in keys], pulses


def simulate(table, mass, labels, mode):
    jobs = [(list(range(len(mass))), 0, 0, list(range(len(table))))]
    prices = [None]*len(mass)
    depths = [None]*len(mass)
    while jobs:
        ids, cost, steps, axes = jobs.pop()
        if len(ids) == 1:
            i, = ids
            require(prices[i] is None, "duplicate leaf")
            prices[i], depths[i] = cost, steps
            continue
        total = sum(mass[i] for i in ids)
        best = None
        live = []
        for j in axes:
            values = table[j]
            head = values[ids[0]]
            if all(values[i] == head for i in ids):
                continue
            live.append(j)
            if mode == "ordered" and best is not None:
                continue
            counts = {}
            for i in ids:
                a = values[i]
                counts[a] = counts.get(a, 0)+mass[i]
            for a, votes in counts.items():
                length, left = labels[a]
                loss = abs(votes*2-total) if mode == "split" else -votes
                choice = loss, length, j, left, a
                if best is None or choice < best:
                    best = choice
        require(best is not None, "indistinguishable leaves")
        _, _, j, _, a = best
        success, failure = [], []
        for i in ids:
            (success if table[j][i] == a else failure).append(i)
        jobs.extend(((success, cost, steps+1, live), (failure, cost+1, steps+1, live)))
    hist = Counter()
    for x, n in zip(prices, mass):
        hist[x] += n
    vals = [mode, len(mass), sum(mass), sum(t*n for t, n in zip(depths, mass)),
            sum(t*n for t, n in zip(prices, mass)), max(depths), max(prices),
            "histogram"]+[f"{k}:{hist[k]}" for k in sorted(hist)]
    return prices, " ".join(map(str, vals))


def verify():
    table, mass, labels = population()
    lines = []
    for title, m in (("programs", mass), ("tables", [1]*len(mass))):
        lines.append("distribution "+title)
        costs = {}
        for mode in ("gain", "split", "ordered"):
            costs[mode], line = simulate(table, m, labels, mode)
            lines.append(line)
            print(title, line.split(" histogram")[0], file=sys.stderr, flush=True)
        for other in ("split", "ordered"):
            tally = [0, 0, 0]
            for q, r, u in zip(costs["gain"], costs[other], m):
                tally[0 if q < r else 1 if q == r else 2] += u
            lines.append("gain-vs-"+other+" "+" ".join(map(str, tally)))
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    record = verify()
    require(record == Path("results/cancellation/trees.txt").read_text(), "tree census differs")
    print("both full populations reproduced")
