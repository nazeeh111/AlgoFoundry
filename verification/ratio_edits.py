"""Independent checks on concrete edits and all small linearized maps.

Reconstruct weight rows by translating prescribed leakage polynomials.
Change prefix weights directly. No calculation of influence values or
prefix bounds from the proof is used to obtain the observed maxima.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from math import comb, gcd, lcm
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.ratio_edits import extremal, infinitesimal, one_edit, restore
from verification.ratio_bounds import leakage, shifted, verify


def make(signed):
    # Coefficients of P(z+1), expanded by successive multiplication by z+1.
    result = [signed[-1]]
    for x in reversed(signed[:-1]):
        result = [result[0]+x, *(a+b for a,b in zip(result, result[1:])), result[-1]]
    return result


def correct(weights, i):
    n = len(weights)-1
    a, b = weights[i+1]*(i+1), weights[i]*(n-i)
    g = gcd(a, b)
    return [x*(a//g if j <= i else b//g) for j, x in enumerate(weights)]


def same(u, v):
    return all(a*v[-1] == b*u[-1] for a, b in zip(u, v, strict=True))


def grid(count):
    # Every signed vector of given l1 norm, with no duplicate zero entries.
    for n in range(5, 10):
        for q in (5, 11):
            for mass in range(1, 4):
                bound = one_edit(n, F(mass, q))
                winner, position = extremal(n, F(mass, q))
                changed = correct(winner, position)
                verify(F(leakage(changed), changed[-1]) == bound, "missed maximum")
                seen = False
                for k in range(1, mass+1):
                    for cuts in combinations(range(1, mass), k-1):
                        edges = (0, *cuts, mass)
                        for signs in product((-1, 1), repeat=k):
                            sizes = [s*(b-a) for s,a,b in zip(signs, edges, edges[1:])]
                            for support in combinations(range(n), k):
                                c = [0]*n+[q]
                                for j, x in zip(support, sizes):
                                    c[j] = x
                                row = make(c)
                                verify(shifted(row) == c and min(row) > 0, "translation")
                                for i in range(n):
                                    w = correct(row, i)
                                    u = leakage(w)*bound.denominator
                                    z = w[-1]*bound.numerator
                                    verify(u <= z, ("excess", n, c, i))
                                    seen |= u == z
                                    count["finite_edits"] += 1
                                count["input_rows"] += 1
                verify(seen, ("missing extremizer", n, mass, q))


def linearized(count):
    # Synchronize each normalized coefficient with its right neighbor
    # one edit at a time. On the tangent space of the positive cone this
    # adds the same offset to all prefix distortions. No product terms.
    for n in range(1, 11):
        multipliers = [comb(n, i) for i in range(n+1)]
        scale = lcm(*multipliers)
        peak = 0
        for t in range(n):
            src = [int(i == t) for i in range(n+1)]
            variation = [v*(scale//c) for v, c in zip(make(src), multipliers)]
            for mask in range(1 << n):
                dev = variation[:]
                for i in range(n):
                    if mask >> i & 1:
                        jump = dev[i+1]-dev[i]
                        for j in range(i+1):
                            dev[j] += jump
                v = leakage([a*b for a, b in zip(multipliers, dev)])
                peak = max(peak, v)
                count["tangent_columns"] += 1
                if t == n-1 and mask == sum(1 << i for i in range(n) if i%2 != t%2):
                    verify(F(v, scale) == infinitesimal(n), "parity example")
        verify(F(peak, scale) == infinitesimal(n), ("first-order peak", n))


def shapes(count):
    # Direct finite input at several perturbation scales, including
    # nearly vanishing and nearly singular coefficient distortions.
    for n in (5, 6, 7, 10, 17, 24, 32, 63, 80, 127):
        for d in (F(1, 10**60), F(2, 7), F(999, 1000)):
            original, pos = extremal(n, d)
            expected = one_edit(n, d)
            verify(F(leakage(original), original[-1]) == d, "input radius")
            actual = restore(original, [pos])
            verify(same(correct(original, pos), actual), "single edit")
            verify(F(leakage(actual), actual[-1]) == expected, ("peak", n, d))
            verify(same(restore(original, range(n)), [comb(n,i) for i in range(n+1)]),
                   "full restoration")
            for indices in ([0, pos, n-1], list(range(0, n, 2))):
                w = original
                for i in reversed(indices):
                    w = correct(w, i)
                verify(same(w, restore(original, indices)), "edit composition")
            count["scale_cases"] += 1


if __name__ == "__main__":
    counts = Counter()
    grid(counts)
    print(dict(counts), flush=True)
    linearized(counts)
    shapes(counts)
    print(dict(counts), flush=True)
