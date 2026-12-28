"""Sharp initial leakage budget for safety under all ratio corrections.

The extremizer has a single error coefficient at order n-1.
The maximizing set of edits leaves indices of the parity of n-1 intact.
The closed formula for maximum leakage is used only through the first
failure region. At larger radii nesting supplies an unsafe example.
"""
from fractions import Fraction
from math import comb

from algofoundry.ratio_budget import check, influence, positive
from algofoundry.ratio_edits import infinitesimal


def _radius(delta):
    check(type(delta) in (int, Fraction) and delta >= 0, "nonnegative rational required")
    return Fraction(delta)


def _maximum(w, d):
    n = len(w)
    if n == 1:
        return d
    p, r = d.numerator, d.denominator
    # Horner evaluation from the left. An edited position multiplies
    # the contributions of all earlier unedited positions by B[i+1]/B[i].
    total = Fraction(0)
    for i, weight in enumerate(w):
        if (n-i) % 2:
            total += weight
        else:
            den = n*r - (n-i)*p
            total *= Fraction(den+p, den)
    return total*d/n


def maximum(n, delta):
    """Exact largest possible E' over rows with E <= delta and all edit sets.

    For n >= 2 use only when delta <= 1/infinitesimal(n). This interval
    includes the sharp threshold for every H >= 1. The one-ratio case
    is just the unedited leakage at any radius.
    """
    d = _radius(delta)
    check(n == 1 or d*infinitesimal(n) <= 1, "radius exceeds the proved interval")
    return _maximum(influence(n), d)


def guaranteed(n, delta, H=2):
    """Every row and every edit set is safe iff the return value is true."""
    d = _radius(delta)
    check(positive(n) and positive(H), "positive integer order and amplitude required")
    return d*infinitesimal(n)*H < 1 and H*_maximum(influence(n), d) < 1


def bracket(n, H=2, steps=20):
    """Exact safe and unsafe bounds, separated by 2^-steps / (H*C)."""
    check(positive(H) and positive(steps), "positive integers required")
    hi = 1/(H*infinitesimal(n))
    lo = Fraction(0)
    w = influence(n)
    for _ in range(steps):
        mid = (lo+hi)/2
        if H*_maximum(w, mid) < 1:
            lo = mid
        else:
            hi = mid
    return lo, hi


def example(n, delta):
    """A positive integer row and edits attaining maximum(), when n >= 2."""
    check(positive(n) and n >= 2, "at least two ratios required")
    d = _radius(delta)
    check(d*infinitesimal(n) <= 1, "radius exceeds the proved interval")
    w = tuple(d.denominator*comb(n, i)-d.numerator*comb(n-1, i) for i in range(n+1))
    return w, tuple(range(n%2, n, 2))


if __name__ == "__main__":
    from argparse import ArgumentParser
    p = ArgumentParser(description=__doc__)
    p.add_argument("n", type=int)
    p.add_argument("--amplitude", type=int, default=2)
    p.add_argument("--steps", type=int, default=20)
    args = p.parse_args()
    low, high = bracket(args.n, args.amplitude, args.steps)
    print("safe initial leakage", low)
    print("unsafe initial leakage", high)
    if args.n > 1:
        print("ratios corrected by a failing example", *example(args.n, high)[1])
