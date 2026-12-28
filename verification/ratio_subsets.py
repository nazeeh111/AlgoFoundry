"""Independent finite-error search on the simplex, including all edit subsets.

The integer search resizes disjoint runs of coefficients from right to left.
A polynomial translation computes leakage before and after each change.
The search never uses the proposed optimal support or the influence row.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from math import comb, gcd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.ratio_subsets import bracket, example, guaranteed, maximum
from verification.ratio_bounds import leakage, verify
from verification.ratio_edits import make


def signed(n, total):
    """All signed vectors with sum norm at most total on an integer mesh."""
    if not n:
        yield ()
        return
    for a in range(-total, total+1):
        for tail in signed(n-1, total-abs(a)):
            yield (a, *tail)


def cuts(n):
    """Partitions into runs. Correct the ratios at consecutive run boundaries."""
    for count in range(n+1):
        for breaks in combinations(range(1, n+1), count):
            ends = (0, *breaks, n+1)
            yield tuple(zip(ends, ends[1:]))


def changed(row, runs):
    n = len(row)-1
    scale = 1
    values = [row[-1]]
    # Work backwards in each run, retaining the original relative weights.
    for a, b in reversed(runs):
        end = b-1
        if b < n+1:
            p = values[0]*b
            q = row[end]*(n-end)
            g = gcd(p, q)
            values = [v*(q//g) for v in values]
            scale = p//g
        else:
            values = []
        values = [x*scale for x in row[a:b]]+values
    return values


def exhaustive(n, delta, total, counts):
    bound = maximum(n, delta)
    blocks = list(cuts(n))
    peak, base = 0, 1
    for vector in signed(n, total):
        poly = [x*delta.numerator for x in vector]+[delta.denominator*total]
        row = make(poly)
        verify(min(row) > 0 and leakage(row) == sum(map(abs, poly[:-1])), "invalid input")
        counts["rows"] += 1
        for partition in blocks:
            out = changed(row, partition)
            error = leakage(out)
            if peak*out[-1] < error*base:
                peak, base = error, out[-1]
        counts["edits"] += len(blocks)
    verify(F(peak, base) == bound, ("maximum differs", n, delta, F(peak, base), bound))


def attain(n, d):
    row, edit = example(n, d)
    verify(F(leakage(row), row[-1]) == d, "wrong leakage")
    breaks = (0, *(i+1 for i in edit), n+1)
    out = changed(row, tuple(zip(breaks, breaks[1:])))
    result = F(leakage(out), out[-1])
    verify(result == maximum(n, d), "failure of equality")
    return result


def main():
    counts = Counter()
    for n in range(2, 9):
        limit = F(4*n, 2*n+3**n-1)
        for d in (limit, limit/2):
            exhaustive(n, d, 3 if n <= 5 else 2, counts)
        print("through", n, dict(counts), flush=True)
    for n, h in product((2, 3, 4, 5, 8, 16, 32, 64, 128), (1, 2, 11)):
        left, right = bracket(n, h, 32)
        verify(right-left == F(4*n, (1 << 32)*h*(2*n+3**n-1)), "bracket size")
        verify(guaranteed(n, left, h) and not guaranteed(n, right, h), "wrong verdict")
        verify(h*attain(n, left) < 1 <= h*attain(n, right), "bad separation")
        counts["brackets"] += 1
    print(dict(counts))


if __name__ == "__main__":
    main()
