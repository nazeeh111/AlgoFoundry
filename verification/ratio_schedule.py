"""Check scheduled repairs with literal score rows and a reachability search.

The comparison enumerates distinct intermediate rows, not all permutations.
Connect each allowed row to the subsets one edit away, and check whether
the final state can still be reached if the reported bound is made strict.
"""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.ratio_schedule import optimal, order_peak, prefix_peak, smooth
from verification.ratio_bounds import leakage, verify
from verification.ratio_edits import make
from verification.ratio_subsets import changed, cuts


def check_columns(n):
    # An erased prefix just extends the first remaining normalized value.
    # Evaluate the whole linear map on each unit column using signed errors.
    multipliers = [comb(n, i) for i in range(n+1)]
    heights = [0]*(n+1)
    for t in range(n):
        original = make([int(j == t) for j in range(n+1)])
        for k in range(n+1):
            v = [(original[k]*multipliers[i] if i < k else original[i]*multipliers[k])
                 for i in range(n+1)]
            heights[k] = max(heights[k], F(leakage(v), multipliers[k]))
    top = max(heights)
    verify((heights.index(top), top) == prefix_peak(n), ("prefix amplification", n))


def check_order(n, row):
    levels = {}
    for runs in cuts(n):
        mask = sum(1 << (i-1) for i, _ in runs if i)
        w = changed(row, runs)
        levels[mask] = F(leakage(w), w[-1])
    best, order = optimal(row)
    trail = [levels[0]]
    mask = 0
    for j in order:
        mask |= 1 << j
        trail.append(levels[mask])
    verify(mask == (1 << n)-1 and max(trail) == best, "unrealized optimum")
    verify(tuple(trail) == order_peak(row, order), "different intermediate rows")

    # A schedule with strictly lower cost must stay in this subgraph.
    todo = [0]
    visited = set()
    while todo:
        a = todo.pop()
        if a in visited or levels[a] >= best:
            continue
        visited.add(a)
        todo.extend(a | (1 << j) for j in range(n) if not (a >> j & 1))
    verify((1 << n)-1 not in visited, "better schedule")
    return best


def main():
    columns = 0
    for n in range(1, 25):
        check_columns(n)
        columns += n*(n+1)
    print("prefix column and state pairs", columns, flush=True)
    for n in range(1, 11):
        for d in (F(1, 100), F(7, 11)):
            row = smooth(n, d)
            expected = [0]*(n-1)+[-d.numerator, d.denominator]
            verify(list(row) == make(expected), "forcing input")
            value = check_order(n, row)
            start, mult = prefix_peak(n)
            left = order_peak(row, range(n))
            verify(max(left) == left[start] == d*mult, "bad extremizer")
            if d == F(1, 100):
                print("order", n, "optimal", value, "increasing", max(left), flush=True)
    print("small schedules, subset states", 2*sum(1 << i for i in range(1, 11)))


if __name__ == "__main__":
    main()
