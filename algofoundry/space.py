"""Sharp dyadic reblocking for a union of origin-anchored integer boxes.

An extent e denotes all integer x with 0 <= x_i < e_i. A box may overlap
or contain any other supplied box. No cell array or tile list is required.
This constructs a guaranteed layout from a feasible one. It need not
find the cheapest augmentation for a given instance.
"""
from argparse import ArgumentParser
from functools import lru_cache
from itertools import combinations, islice
from math import comb, prod
import json


def positive(n):
    return type(n) is int and n > 0


def dyadic(n):
    return positive(n) and n & (n - 1) == 0


def ceiling(n):
    return 1 << (n - 1).bit_length()


def groups(d):
    """Return counts of triples and pairs in one minimum partition."""
    triples, remainder = divmod(d, 3)
    if remainder == 1:
        return triples - 1, 2
    return triples, int(remainder == 2)


def constants(d):
    """Return (minimum product, budget multiplier J, sharp integer factor)."""
    if not positive(d):
        raise ValueError("dimension must be a positive integer")
    if d == 1:
        return 2, 2, 1
    if d == 2:
        return 3, 4, 3
    a, b = groups(d)
    product = 5**a * 3**b
    multiplier = 1 << (product.bit_length() - 1)
    q = 1 << d
    return product, multiplier, q - q // multiplier


def count(boxes, sides):
    """Count the union of origin grids by disjoint one-coordinate slabs."""
    @lru_cache(maxsize=4096)
    def visit(upper):
        if len(upper) == 1:
            return prod(upper[0])
        if len(upper[0]) == 1:
            return max(t[0] for t in upper)
        total = before = 0
        for end in sorted({v[-1] for v in upper}):
            face = tuple(sorted({v[:-1] for v in upper if v[-1] >= end}))
            total += (end - before) * visit(face)
            before = end
        return total

    grid = {tuple((x + s - 1) // s for x, s in zip(e, sides, strict=True))
            for e in boxes}
    try:
        return visit(tuple(sorted(grid)))
    finally:
        visit.cache_clear()


def reblock(boxes, sides, budget):
    """Construct a dyadic layout preserving entries within the sharp bound."""
    d = len(sides)
    if not d or not all(map(positive, sides)) or not dyadic(budget):
        raise ValueError("expected positive integer sides and a dyadic budget")
    boxes = tuple(tuple(e) for e in boxes)
    if not boxes or any(len(e) != d or not all(map(positive, e)) for e in boxes):
        raise ValueError("each box must have a positive extent on every axis")
    _, j, bound = constants(d)
    original = count(boxes, sides)
    if original * prod(sides) > budget:
        raise ValueError("input layout exceeds budget")
    up = tuple(map(ceiling, sides))
    g = count(boxes, up)
    volume = prod(up)
    result = list(up)
    method = "round"
    if g * volume > bound * budget:
        level = (budget << d) // volume
        if d == 5:
            if level == 2*j:
                method = "missing pair"
                x, y = next((a, b) for a, b in combinations(range(5), 2)
                            if all(e[a] <= sides[a] or e[b] <= sides[b] for e in boxes))
                result = [2*t for t in up]
                result[x], result[y] = up[x] // 4, up[y] // 2
            else:
                method = "long axes"
                order = sorted(range(d), key=lambda i: all(e[i] <= 2*sides[i] for e in boxes))
                x, y, z = order[:3]
                result[x], result[y], result[z] = 2*up[x], 2*up[y], up[z] // 4
        else:
            triples, pairs = groups(d)
            method = "minimum partition"
            if d in (6, 7, 9) and level >= 4*j:
                triples, pairs = (1 if level >= 1 << d else 2), 0
                method = "partial partition"
            for i in range(0, 3*triples, 3):
                result[i:i+3] = [2*up[i], 2*up[i+1], up[i+2] // 4]
            for i in range(3*triples, 3*triples + 2*pairs, 2):
                result[i:i+2] = [2*up[i], up[i+1] // 2]
    if not all(map(dyadic, result)) or prod(result) != volume:
        raise ArithmeticError("invalid dyadic redistribution")
    entries = count(boxes, result)
    if entries > original or entries * volume > bound * budget:
        raise ArithmeticError("reblocking violated its guarantee")
    return dict(method=method, bound=bound, budget=budget, original_entries=original,
                original_slots=original * prod(sides), rounded_entries=g,
                rounded_slots=g * volume, sides=result, entries=entries, slots=entries*volume)


def ideal(d, max_points=4096):
    """Explicit binary witness as bit masks, with a configurable output limit."""
    if not positive(max_points):
        raise ValueError("max_points must be positive")
    _, j, _ = constants(d)
    h = j - 1
    if h > max_points:
        raise ValueError(f"witness requires {h} points, increase max_points explicitly")
    if d < 4:
        return (0,) if d == 1 else (0, 1, 2)
    masks = []
    r = 0
    while len(masks) + comb(d, r) < h:
        masks.extend(sum(1 << i for i in s) for s in combinations(range(d), r))
        r += 1
    top = {sum(1 << i for i in s)
           for s in islice(combinations(range(d), r), h - len(masks))}
    degrees = [sum((s >> i) & 1 for s in top) for i in range(d)]
    while max(degrees) - min(degrees) > 1:
        a = degrees.index(max(degrees))
        b = degrees.index(min(degrees))
        source, target = 1 << a, 1 << b
        both = source | target
        s = min(t for t in top if t & both == source and t ^ both not in top)
        top.remove(s)
        top.add(s ^ both)
        degrees[a] -= 1
        degrees[b] += 1
    return tuple(masks + sorted(top))


def witness(d, max_points=4096):
    """Inflate the balanced ideal using the smallest feasible power of two M."""
    masks = ideal(d, max_points)
    _, j, _ = constants(d)
    m = 1
    while len(masks) * (m + 1)**d > j * m**d:
        m *= 2
    all_masks = set(masks)
    maximal = [s for s in masks if all(s | 1 << i not in all_masks
                                       for i in range(d) if not s & (1 << i))]
    boxes = [[(m + 1) * (1 + (s >> i & 1)) for i in range(d)] for s in maximal]
    return dict(boxes=boxes, sides=[m + 1]*d, budget=j*m**d)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--witness", type=int, help="construct the sharp example in dimension d")
    src.add_argument("--input", type=json.loads, help="JSON object with boxes, sides, budget")
    parser.add_argument("--max-points", type=int, default=4096)
    args = parser.parse_args()
    task = witness(args.witness, args.max_points) if args.witness is not None else args.input
    answer = reblock(**task)
    print(json.dumps(dict(instance=task, layout=answer), indent=2))
