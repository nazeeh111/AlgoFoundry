"""Classify the effect of positive real signed lessons, without a magnitude cutoff.

The training blocks themselves are finite. Here an arbitrary sequence of
solvable two- and three-event sources may replace the early block, leaving
the later block fixed. The four-event census is a separate check on the
individual arithmetic task that identifies the winning program.
"""
from collections import defaultdict
from itertools import combinations, product
from math import gcd
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.quiet_game import check, DELTA
from verification.quiet_panel import ACTIONS, positive, satisfying

OUT = Path("results/routed/balance-sources.json")
DIRECTIONS = {d: z for z, d in enumerate(DELTA)}


def constraints(values):
    """Pair placements from signed sums. None means a marked zero."""
    labels = defaultdict(set)
    for signs in product((-1, 0, 1), repeat=len(values)):
        mask = sum(1 << i for i, v in enumerate(signs) if v)
        total = sum(a*b for a, b in zip(values, signs, strict=True))
        if total == 0 and mask & 1:
            return None
        if total > 0 and mask.bit_count() <= 3:
            labels[total].add(mask)
    signatures = defaultdict(set)
    for masks in labels.values():
        flags = tuple(int(any(x.bit_count() == k and (x & 1) == j for x in masks))
                      for k in range(1, 4) for j in (1, 0))
        for x in masks:
            signatures[x].add(flags)
    out = set()
    for a, x in signatures.items():
        if a & 1:
            for b, y in signatures.items():
                if not a & b:
                    for u, v in product(x, y):
                        out.add(tuple(i-j for i, j in zip(u, v, strict=True)))
    return frozenset(out)


def primitive(v):
    """Normalize a nonzero integer direction up to sign."""
    unit = gcd(*v)
    check(unit > 0, "zero direction")
    if next(i for i in v if i) < 0:
        unit = -unit
    return tuple(i // unit for i in v)


def early():
    # For two events the ratios 1, 2, 1/2 and all other positive ratios
    # exhaust the equalities between signed partial sums. The first is ambiguous.
    for x in ((1, 1), (2, 1), (1, 2), (3, 1)):
        ds = constraints(x)
        if ds is not None:
            check(all(positive(ACTIONS[i], d) for i in (11312, 11344) for d in ds),
                  "unexpected two-event effect")
    planes = {primitive(v) for v in product(range(-2, 3), repeat=3) if min(v) < 0 < max(v)}
    rays = set()
    for (a, b, c), (i, j, k) in combinations(planes, 2):
        vector = primitive((b*k-c*j, c*i-a*k, a*j-b*i))
        if min(vector) > 0:
            rays.add(vector)

    def pattern(x):
        a, b, c = x
        return frozenset(f for f in planes if f[0]*a + f[1]*b + f[2]*c == 0)

    possible = {frozenset(), *(frozenset([f]) for f in planes), *map(pattern, rays)}
    representatives = {}
    for x in product(range(1, 9), repeat=3):
        representatives.setdefault(pattern(x), x)
    check(set(representatives) == possible and len(possible) == 113, "incomplete patterns")
    bad = {}
    valid = 0
    kinds = set()
    for x in representatives.values():
        ds = constraints(x)
        if ds is None:
            continue
        valid += 1
        kinds.add(ds)
        check(all(positive(ACTIONS[11312], d) for d in ds), "lost universal challenger")
        errors = [DIRECTIONS[d] for d in ds if not positive(ACTIONS[11344], d)]
        if errors:
            check(x in rays and len(errors) == 1, "exception is not a ray")
            for j in (13648, 14512):
                check(not positive(ACTIONS[j], DELTA[errors[0]]), "another old leader")
            bad[(x[0], *sorted(x[1:]))] = errors[0]
    check(bad == {(2, 1, 4): 280, (3, 1, 1): 316, (4, 2, 3): 388, (5, 1, 3): 316},
          "unexpected early triggers")
    return dict(planes=len(planes), rays=len(rays), patterns=len(possible),
                valid=valid, distinct=len(kinds), triggers=[[*x, d] for x, d in sorted(bad.items())])


def canonical(x):
    if not all(x):
        return None
    return primitive((abs(x[0]), *sorted(map(abs, x[1:]))))


def generic(basis):
    """Force exactly the equalities holding identically on this subspace.

    For a form with coefficients of magnitude at most two, a nonzero
    evaluation on the next basis vector dominates the accumulated value.
    """
    x = (0, 0, 0, 0)
    for row in basis:
        multiplier = 1 + 2*sum(map(abs, x))
        x = tuple(a + multiplier*b for a, b in zip(x, row, strict=True))
    return canonical(x)


def dot4(u, v):
    a, b, c, d = u
    return a*v[0]+b*v[1]+c*v[2]+d*v[3]


def intersect(basis, normal):
    values = [dot4(v, normal) for v in basis]
    k = next((i for i, x in enumerate(values) if x), None)
    if k is None:
        return None
    return tuple(primitive(tuple(values[k]*x-values[i]*y
                                 for x, y in zip(v, basis[k], strict=True)))
                 for i, v in enumerate(basis) if i != k)


def four_representatives():
    """Visit every possible rank of the vanishing forms for four events."""
    normals = {primitive(f) for f in product(range(-2, 3), repeat=4) if any(f)}
    # A coordinate cannot be zero. A marked signed zero makes the task ambiguous.
    legal = sorted(f for f in normals if sum(map(bool, f)) >= 2
                   and not (f[0] and max(map(abs, f)) == 1))
    # Only the first normal is reduced by sign changes and nuisance permutations.
    seeds = sorted({(abs(f[0]), *sorted(map(abs, f[1:]))) for f in legal})
    full = tuple(tuple(int(i == j) for i in range(4)) for j in range(4))
    hyperplanes = [intersect(full, f) for f in seeds]
    planes = {}
    for basis in hyperplanes:
        for f in legal:
            pair = intersect(basis, f)
            if pair is None:
                continue
            u, v = pair
            key = primitive(tuple(u[i]*v[j] - u[j]*v[i] for i, j in combinations(range(4), 2)))
            if key not in planes:
                x = generic(pair)
                if x and not marked_zero(x):
                    planes[key] = pair
    rays = set()
    for u, v in planes.values():
        for f in legal:
            a, b = dot4(u, f), dot4(v, f)
            if a or b:
                x = canonical(tuple(b*y - a*z for y, z in zip(u, v, strict=True)))
                if x and not marked_zero(x):
                    rays.add(x)
    check((len(normals), len(legal), len(seeds)) == (272, 242, 17), "normal inventory")
    return [{generic(full)}, set(map(generic, hyperplanes)), set(map(generic, planes.values())), rays]


def marked_zero(x):
    a, b, c, d = x
    return any(a == i+j+k for i in (-b, 0, b) for j in (-c, 0, c) for k in (-d, 0, d))


def four():
    isolated = defaultdict(list)
    kinds = set()
    samples = []
    for rank, group in enumerate(four_representatives()):
        count = 0
        for x in sorted(group):
            ds = constraints(x)
            check(ds is not None, "marked zero")
            kinds.add(ds)
            mask = satisfying(ds)
            if mask.bit_count() == 1:
                check(rank == 3, "a positive-dimensional family forces a unique program")
                isolated[mask.bit_length()-1].append(x)
                count += 1
        samples.append([len(group), count])
    check(isolated[8444] == [(5, 3, 3, 4)], "unexpected class for the learned program")
    ds = constraints((5, 3, 3, 4))
    small = (318, 352, 368, 579)
    check(all(DELTA[d] in ds for d in small) and satisfying(ds) == 1 << 8444, "teaching set")
    check(all(satisfying(t).bit_count() > 1 for t in combinations(ds, 3)),
          "three comparisons suffice")
    check(satisfying(DELTA[d] for d in small) == 1 << 8444, "four-comparison proof")
    return dict(samples=samples, distinct=len(kinds),
                isolated={str(k): [list(x) for x in group] for k, group in sorted(isolated.items())},
                lesson=sorted(DIRECTIONS[d] for d in ds), teaching=list(small))


if __name__ == "__main__":
    data = dict(early=early(), four=four())
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(data, sort_keys=True, separators=(",", ":")))
    else:
        check(sys.argv[1:] == [] and data == json.loads(OUT.read_bytes()), "different arithmetic census")
        print("Earlier lessons", data["early"])
        print("Four events", data["four"]["samples"], data["four"]["distinct"], "distinct tasks")
