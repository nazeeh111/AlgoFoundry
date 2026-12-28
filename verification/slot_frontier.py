"""Certify both sides of every slot threshold by independent budget solves."""
from argparse import ArgumentParser
from collections import Counter
import csv
from fractions import Fraction
from functools import lru_cache
from io import StringIO
from itertools import product
from math import prod
from pathlib import Path
import runpy
from statistics import median
from subprocess import run

ROOT = Path("results/tiles")
BASE = runpy.run_path(str(Path(__file__).with_name("mixed_tiles.py")))
check = BASE["require"]


def physical(kind, n, w, shape):
    """Recount all sites at their specified strides, last coordinate first."""
    mult = kind == "cross"
    terms = []
    for weight, s in reversed(list(zip(w, shape, strict=True))):
        a = []
        j = 0
        while True:
            y = 1 + weight*j if mult else weight*j*(j+1)//2
            if y > n:
                break
            a.append(y)
            j += s
        terms.append(a)

    @lru_cache(None)
    def total(i, remaining):
        if i == len(w):
            return 1
        return sum(total(i+1, remaining//t if mult else remaining-t)
                   for t in terms[i] if t <= remaining)

    value = total(0, n)
    total.cache_clear()
    return value


def small(driver):
    rows, answers = [], []
    for family in ("line", "ball", "rotor", "cross"):
        for n in (4, 7, 11):
            for w in ([1], [1, 2], [2, 2], [3, 1, 2], [1, 2, 1, 3]):
                row = dict(kind=family, n=n, weights=w)
                points = BASE["literal"](row)
                choices = [[1 << j for j in range(max(axis).bit_length()+1)]
                           for axis in zip(*points)]
                bills = []
                for side in product(*choices):
                    h = len({tuple(x//z for x, z in zip(p, side)) for p in points})
                    bills.append((h*prod(side), h, side))
                for target in sorted({1, 2, len(points), len(points)+1}
                                     | {h for c, h, s in bills}):
                    rows.append(dict(row, capacity=target))
                    answers.append((len(points), min(t for t in bills if t[1] <= target)))
    for r, line in zip(answers, BASE["invoke"]([driver], rows), strict=True):
        n, (cost, h, side) = r
        found = list(map(int, line.split()))
        check(found[:-5] == [n, prod(side).bit_length()-1, h, *side]
              and cost == found[2] << found[1], ("literal", side, line))
    for bad in (b"", b"xx 5 10 2 1 1", b"ball 2 0 2 1 1", b"line 2 1 2 0 1",
                b"cross 301 1 1 1", b"line 12 1 10 1 1 1", b"rotor 1 1 1 1"):
        trial = run([driver], input=bad, stdout=-1, stderr=-1)
        check(trial.returncode == 2 and not trial.stdout, "bad input accepted")
    print("literal threshold cases", len(rows), flush=True)


def threshold(driver, solver):
    with (ROOT / "integer.csv").open() as f:
        old = list(csv.DictReader(f))
    tasks = [dict(kind=t["case"].split("-")[0], n=int(t["radius"]),
                  weights=tuple(map(int, t["weights"].split())), capacity=int(t["exact"]))
             for t in old]
    check(len(tasks) == 512 and len({t["case"] for t in old}) == 512, "case roster")
    raw = BASE["invoke"]([driver], tasks)
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("case", "target", "bits", "entries", "slots", "widths",
                     "start_bits", "first_bits", "nodes", "cuts", "leaves"))
    at, below, premiums = [], [], []
    details = Counter()
    for t, q, line in zip(old, tasks, raw, strict=True):
        name = t["case"]
        vals = list(map(int, line.split()))
        cells, b, h, *widths = vals[:-5]
        start, first, nodes, cuts, leaves = vals[-5:]
        size, target, cap = int(t["cells"]), q["capacity"], int(t["capacity"])
        slots = h << b
        check((h <= target and cells == size and start <= first <= b
               and 0 < leaves <= nodes-cuts and 0 <= cuts < nodes
               and len(widths) == len(q["weights"]) and 1 << b == prod(widths)
               and all(s > 0 and s & (s-1) == 0 for s in widths)
               and physical(q["kind"], q["n"], q["weights"], widths) == h
               and start == ((cells-1)//target).bit_length()), ("invalid witness", name))
        check(slots >= int(t["slots"]) >= size
              and (slots > cap) == (int(t["dyadic"]) > target), ("consistency", name))
        at.append(dict(q, capacity=slots))
        if slots > size:
            below.append((dict(q, capacity=slots-1), target, name))
        else:
            details["volume_floor"] += 1
        if slots > cap:
            premiums.append(Fraction(slots, cap))
            details["at_first_possible_level"] += first == (cap//target).bit_length()
        details.update(nodes=nodes, cuts=cuts, leaves=leaves, later_ties=int(b > first))
        writer.writerow((name, target, b, h, slots, " ".join(map(str, widths)), *vals[-5:]))
    invoke = BASE["invoke"]
    for line, original in zip(invoke([solver, "--dyadic"], at), raw, strict=True):
        target = list(map(int, original.split()))[:-5]
        cells, b, h, *side = target
        check(list(map(int, line.split()))[:-6] == [cells, h, h << b, *side],
              ("slot optimum or tie disagrees", original, line))
    answers = invoke([solver, "--dyadic"], [t for t, _, _ in below])
    for line, (_, target, name) in zip(answers, below, strict=True):
        check(int(line.split()[1]) > target, ("smaller bill feasible", name))
    print("boundary checks", len(at), len(below), dict(details))
    print("above original", len(premiums), "median", median(premiums), "max", max(premiums))
    print("above 1.25, 1.5, 2", [sum(x > v for x in premiums)
                                 for v in (Fraction(5,4), Fraction(3,2), 2)])
    return stream.getvalue().encode()


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--front", type=Path, required=True)
    p.add_argument("--budget", type=Path, required=True)
    p.add_argument("--new-file", type=Path)
    args = p.parse_args()
    front = args.front.resolve()
    small(front)
    data = threshold(front, args.budget.resolve())
    if args.new_file is not None:
        with args.new_file.open("xb") as f:
            f.write(data)
    else:
        check((ROOT / "slot-frontier.csv").read_bytes() == data, "threshold table mismatch")
