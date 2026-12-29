"""Compare the sum compilers with every raw routing on small alphabets.

The oracle generates complete multi-channel observations. It never merges
channels, tests signed differences, or reasons from a total.
"""
from itertools import combinations_with_replacement, product
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed_sum import folded, signed


def require(ok, detail):
    if not ok:
        raise ArithmeticError(detail)


def truth(events, channels):
    for amplitudes in product(*events):
        for sites in product(range(channels), repeat=len(events)):
            obs = [0]*channels
            for where, amount in zip(sites, amplitudes, strict=True):
                obs[where] += amount
            yield tuple(obs), sites[0]


def audit(events, channels, periods, totals, magnitudes=None):
    raw = list(truth(events, channels))
    require(len(raw) == prod(map(len, events))*channels**len(events), "incomplete enumeration")
    for m in periods:
        truth_table = {}
        conflict = False
        for signal, target in raw:
            row = tuple(x % m for x in signal) if m else signal
            if truth_table.setdefault(row, target) != target:
                conflict = True
        programs = [folded(events, m)]
        if magnitudes is not None:
            programs.append(signed(magnitudes, m))
        totals[0] += 1
        totals[1] += len(raw)
        totals[2] += int(conflict)
        for decoder in programs:
            require((decoder is None) == conflict, (events, channels, m, conflict))
            if decoder is None:
                continue
            for row, target in truth_table.items():
                require(decoder.select(row) == target, (events, channels, m, row))
            totals[3] += len(truth_table)


def census():
    fixed = [0]*4
    mixed = [0]*4
    periods = [None, *range(2, 13)]
    for target in range(1, 5):
        for n in range(4):
            for rest in combinations_with_replacement(range(1, 5), n):
                values = (target, *rest)
                audit([(-v, v) for v in values], 3, periods, fixed, values)
    for values in [(10,1,5,8), (13,2,2,3,4), (2,1,4), (2,1)]:
        audit([(-v, v) for v in values], 4, [None, 4, 10, 29], fixed, values)
    for size in range(1, 5):
        choices = [(0, 1), (-1, 1, 2), (3, -5)]
        for events in product(choices, repeat=size):
            audit(events, 3, [None, 5, 8, 17], mixed)
    return fixed, mixed


def growth():
    for m in (1, 2, 3, 8, 17, 32, 64):
        values = (m,) + (1,)*(m-1)
        p = 2*m+1
        small = signed(values, p)
        full = folded([(-a, a) for a in values], p)
        require(small is not None and full is not None, "unexpected ambiguity")
        require(len(small.sums) == m and len(full.pairs) == 2*m*m, "table size")
        for row, target in (((m-1, m, 0), 1), ((1, 0, 0), 0), ((0, 0, -1), 2)):
            require(full.select(row) == small.select(row) == target, "saturation family")
        print("events", m, "modulus", p, "sums", m, "pairs", 2*m*m)


if __name__ == "__main__":
    print("cases / raw histories / ambiguous / decoder evaluations")
    fixed, mixed = census()
    print("signed", *fixed)
    print("arbitrary", *mixed)
    require(fixed == [1696, 1504800, 1307, 143728], "signed coverage")
    require(mixed == [480, 816816, 461, 531], "mixed coverage")
    growth()
