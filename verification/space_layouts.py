"""Try to falsify sharp slot bounds directly on finite grids.

This checks actual integer placements and the output of the constructive
algorithm. It never uses either polynomial checker. Run from the project
root with python3 -IB verification/space_layouts.py.
"""
from collections import Counter
from itertools import product, combinations
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.space import constants, count, ideal, reblock, witness


def require(result, detail):
    if not result:
        raise ValueError(detail)


def compositions(n, d):
    if d == 1:
        yield (n,)
    else:
        for i in range(n + 1):
            for tail in compositions(n - i, d - 1):
                yield (i,) + tail


def grid(boxes, sides):
    """Assign each cell to a quotient vector, including boundary cells."""
    return {tuple(x // s for x, s in zip(pt, sides, strict=True))
            for box in boxes for pt in product(*(range(t) for t in box))}


def plane():
    boxes = [(18, 9), (9, 18)]
    all_costs = []
    powers = []
    for x, y in product(range(1, 33), repeat=2):
        entries = len(grid(boxes, (x, y)))
        a = entries * x * y
        all_costs.append((entries, a, x, y))
        if x & (x - 1) == y & (y - 1) == 0:
            powers.append((entries, a, x, y))
    integer = min(t for t in all_costs if t[1] <= 256)
    binary = min(t for t in powers if t[1] <= 256)
    same = min(t[1] for t in powers if t[0] <= integer[0])
    require((integer, binary[:2], same) == ((3, 243, 9, 9), (126, 252), 768), "plane")
    print("plane", integer, binary, same)


def physical(limit=8):
    tested = Counter()
    for d in range(2, limit + 1):
        task = witness(d)
        measured = reblock(**task)
        h = measured["original_entries"]
        edge = task["sides"][0]
        m = edge - 1
        masks = []
        for s in range(2**d):
            p = [edge if s >> i & 1 else 0 for i in range(d)]
            if any(all(x < a for x, a in zip(p, b)) for b in task["boxes"]):
                masks.append(s)
        require(len(masks) == h and set(masks) == set(ideal(d)), ("binary", d))
        require(measured["slots"] == task["budget"] * measured["bound"], ("factor", d))
        # For side 4M / 2^j, count all grid intersections with [0,edge)
        # and [edge,2*edge). Invalid fractional sides are never tested.
        cuts = []
        for j in range(d + 2):
            side = 4*m // (1 << j)
            if side == 0:
                break
            bits = Counter(x // edge for x in range(0, 2*edge, side))
            cuts.append((bits[0], bits[1]))
        for loss in (0, 1):
            for exponent in compositions(d + loss, d):
                if max(exponent) >= len(cuts):
                    continue
                weights = [cuts[j] for j in exponent]
                value = 0
                for s in masks:
                    value += prod(t[(s >> i) & 1] for i, t in enumerate(weights))
                    if value > h:
                        break
                if loss or (d >= 4 and set(exponent) != {1}):
                    require(value > h, ("strict", d, exponent, value))
                else:
                    require(value >= h, ("weak", d, exponent, value))
                tested["half" if loss else "balanced"] += 1
    print("physical profiles through d =", limit, dict(tested))


def upper():
    # Each family triggers redistribution instead of accepting ordinary
    # upward rounding. These are supplied feasible layouts, not optima.
    methods = Counter()
    for d in range(3, 19):
        levels = [1 << d]
        if d in (5, 9):
            levels.append(1 << (d - 1))
        for level in levels:
            m = 1 << (2 * d + 2)
            if level == 1 << d:
                boxes = [[(1 if i == j else 2)*(m+1) for i in range(d)] for j in range(d)]
            elif d == 5:
                boxes = [[(1 + int(i in pair))*(m+1) for i in range(d)]
                         for pair in combinations(range(d), 2) if pair != (0, 1)]
            else:
                # Puncture one (d-1)-cube and use a single low slab on the last axis.
                boxes = [[(1 if i in (j, d-1) else 2)*(m+1)
                          for i in range(d)] for j in range(d-1)]
            task = dict(boxes=boxes, sides=[m+1]*d, budget=level*m**d)
            x = reblock(**task)
            require(x["method"] != "round" and x["original_entries"] == level-1
                    and x["slots"] < x["rounded_slots"], ("trigger", d, level))
            methods[x["method"]] += 1
    # Long-axis case with two embedded nonbinary tails, 31 original
    # cells and 29 surviving after rounding.
    d, m = 5, 512
    binary = [s for s in sorted(range(32), key=int.bit_count)[:27]]
    boxes = [[(1 + (s >> i & 1))*(m+1) for i in range(d)] for s in binary]
    boxes.extend([[(4 if i == a else 1)*(m+1) for i in range(d)] for a in (1, 4)])
    example = reblock(boxes, [m+1]*d, 32*m**d)
    require(example["original_entries"] == 31 and example["rounded_entries"] == 29
            and example["method"] == "long axes", ("nonbinary", example))
    methods[example["method"]] += 1
    print("reshaped", dict(methods))


def arbitrary():
    rng = Random(30571)
    for case in range(480):
        d = 1 + case % 5
        boxes = [[rng.randrange(1, 6) for _ in range(d)] for _ in range(1 + case % 4)]
        r = tuple(rng.randrange(1, 8) for _ in range(d))
        exact = len(grid(boxes, r))
        require(count(boxes, r) == exact, ("count", case))
        budget = 1 << (exact * prod(r) - 1).bit_length()
        x = reblock(boxes, r, budget)
        u = x["sides"]
        g = len(grid(boxes, u))
        require(g == x["entries"] <= exact and g * prod(u) <= constants(d)[2] * budget,
                ("upper", case, x))
    print("literal arbitrary cases", case + 1)


if __name__ == "__main__":
    plane()
    upper()
    physical()
    arbitrary()
