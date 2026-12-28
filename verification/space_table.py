"""Recompute the 512 layout comparisons directly from the printed inputs.

The four input fields are case name, weights, radius and capacity. No
stored layout or price enters the count. The output table also includes
the implementation-specific counters of the two optional C++17 solvers.
"""
from argparse import ArgumentParser
from bisect import bisect_right
import csv
from functools import lru_cache
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import runpy
from statistics import median

ROOT = Path("results/tiles")
helpers = runpy.run_path(str(Path(__file__).with_name("mixed_tiles.py")))
check = helpers["require"]


def ref(kind, n, weights, cap, binary_optimum):
    times = kind == "cross"
    d = len(weights)

    def charge(i, t):
        w = weights[i]
        return 1 + t*w if times else t*(t+1)*w//2

    axes = []
    for i in range(d):
        values = [charge(i, t) for t in range(n+1)]
        axes.append(values[:bisect_right(values, n)])
    unit = (1,)*d

    def entries(side):
        # Solve each specified shape separately. The longest coordinate
        # is counted last by a single binary search.
        a = sorted((v[::s] for v, s in zip(axes, side)), key=len)

        @lru_cache(None)
        def visit(t, z):
            v = a[t]
            m = bisect_right(v, z)
            if t + 1 == d:
                return m
            if times:
                return sum(visit(t+1, z//y) for y in v[:m])
            return sum(visit(t+1, z-y) for y in v[:m])

        result = visit(0, n)
        visit.cache_clear()
        return result

    size = entries(unit)
    path = binary = size
    for k in range(2):
        s = list(unit)
        while prod(s) <= cap:
            h = entries(s)
            if h * prod(s) <= cap:
                path = min(path, h)
            options = [(charge(i, s[i]+k), i if k else -i, i)
                       for i in range(d) if s[i] < len(axes[i])]
            if not options:
                break
            s[min(options)[-1]] += 1

    def dyadic(low, side, volume):
        nonlocal binary
        h = entries(side)
        if h * volume <= cap:
            binary = min(binary, h)
            for i in range(low, d):
                if side[i] < len(axes[i]):
                    next_side = side[:i] + (2*side[i],) + side[i+1:]
                    dyadic(i, next_side, volume*2)

    if binary_optimum is None:
        dyadic(0, unit, 1)
    else:
        binary = binary_optimum
    return size, path, binary


def cases(prices):
    seen = set()
    with (ROOT / "integer.csv").open(newline="") as stream:
        for record in csv.DictReader(stream):
            name = record["case"]
            kind, group, index = name.split("-")
            check(kind in ("rotor", "cross") and 0 <= int(group) < 32
                  and 0 <= int(index) < 8 and name not in seen
                  and name == f"{kind}-{int(group):02d}-{int(index)}", "bad name")
            seen.add(name)
            n, cap = int(record["radius"]), int(record["capacity"])
            w = tuple(map(int, record["weights"].split()))
            check(2 <= n <= 300 and 4 <= len(w) <= 9 and all(1 <= v <= n for v in w),
                  "bad dimensions")
            size, path, binary = ref(kind, n, w, cap, prices.get(name))
            check(cap == 1 << ((size-1).bit_length() + (int(index) % 2 == 0)), "wrong cap")
            check([size, path, binary] == [int(record[k]) for k in ("cells", "paths", "dyadic")],
                  ("independent reference differs", name))
            if len(seen) % 128 == 0:
                print("path and volume checks", len(seen), flush=True)
            yield name, dict(kind=kind, n=n, capacity=cap, weights=w, size=size), dict(
                dyadic=binary, path=path)
    check(len(seen) == 512, "incomplete table")


def from_boundaries(driver, front):
    """Obtain dyadic prices with one solver and prove both sides with another."""
    with (ROOT / "integer.csv").open() as f:
        original = list(csv.DictReader(f))
    tasks = [dict(kind=r["case"].split("-")[0], n=int(r["radius"]),
                  weights=tuple(map(int, r["weights"].split())), capacity=int(r["capacity"]))
             for r in original]
    query = helpers["invoke"]
    answers = query([driver, "--dyadic"], tasks)
    prices, targets, expected = {}, [], []
    for t, o, line in zip(tasks, original, answers, strict=True):
        h = int(line.split()[1])
        prices[o["case"]] = h
        for value in (h, h-1):
            if value > 0:
                targets.append(dict(t, capacity=value))
                expected.append((t["capacity"], value == h))
    for line, (cap, possible) in zip(query([front], targets), expected, strict=True):
        cells, b, cost = map(int, line.split()[:3])
        check(0 < cells <= cap and (cost << b <= cap) == possible, "dyadic price boundary")
    print("binary threshold checks", len(targets), flush=True)
    return prices


def verify(driver, reference, front):
    prices = from_boundaries(driver, front) if front else {}
    source = list(cases(prices))
    print("independent physical counts and path and dyadic minima", len(source), flush=True)
    raw = (ROOT / "integer.csv").read_bytes()
    totals = json.loads((ROOT / "integer-check.json").read_bytes())
    check(totals["table"] == sha256(raw).hexdigest(), "table hash")
    timings = json.loads((ROOT / "integer-clock.json").read_bytes())
    for option, counters in timings["counters"].items():
        a = [x for x in timings["records"] if x["mode"] == option]
        check(sorted(x["round"] for x in a) == list(range(5)), "clock coverage")
        if option == "default":
            check(all(totals["groups"]["all"][k] == v for k, v in counters.items()),
                  "wrong default work")
        print(option, "recorded CPU seconds", median(x["ticks"]/x["rate"] for x in a))
    if driver is None:
        print("C++ integer optima not rerun. Supply --driver and --reference to check.")
        return
    rows = [r for name, r, caps in source]
    invoke = helpers["invoke"]
    helpers["small"](driver, reference)
    main = invoke([driver], rows)
    dyadic = invoke([driver, "--dyadic"], rows)
    full = invoke([reference], rows)
    found, report = helpers["calculate"](source, main, dyadic, full)
    check(found == raw and report == totals, "integer table or counts differ")
    print("independently verified all integer optima", report["groups"]["all"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--driver", type=Path)
    p.add_argument("--reference", type=Path)
    p.add_argument("--front", type=Path, help="accelerate dyadic verification via slot thresholds")
    a = p.parse_args()
    if a.front and not a.driver:
        p.error("a frontier check requires the budget driver")
    if (a.driver is None) != (a.reference is None):
        p.error("provide both executables or neither")
    verify(a.driver and a.driver.resolve(), a.reference and a.reference.resolve(),
           a.front and a.front.resolve())
