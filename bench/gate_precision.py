"""Find exact precision thresholds for one correctly rounded intermediate.

This is a mathematical comparison. The intermediate is rounded directly
from the true value of the whole activation, without any arithmetic errors
in its subexpressions. No result here assumes that libm provides this.
"""
from collections import Counter
from hashlib import sha256
from struct import pack

from bench.bittruth import Format, SIGN, GATES, blank, check, finite


def first_safe(fmt, exact, lo, hi, emin):
    """Least precision above the target that gives the correct result forever."""
    if exact % 2 == 0:
        return fmt.fraction+2
    low, high = fmt.fraction+1, 188
    while high-low > 1:
        p = (low+high)//2
        a, b = (fmt.intermediate(v, p, emin) for v in (lo, hi))
        check(a == b, ("insufficient enclosure", fmt, p, exact))
        if a == exact:
            high = p
        else:
            low = p
    check(high < 188, ("unresolved outside searched precision range", fmt, exact))
    return high


def threshold(rows):
    v = max(t for t, _, _ in rows)
    cases = [(i, w) for t, i, w in rows if t == v]
    return [v, len(cases), list(cases[0])]


def summary(rows, fraction):
    split = 2 << fraction
    return dict(all=threshold(rows),
                rest=threshold([(p, i, j) for p, i, j in rows if (i & 32767) >= split]),
                histogram=sorted(Counter(p for p, _, _ in rows).items()))


def study(fraction, stream=None):
    fmt = Format(fraction)
    bits = {f: blank(fraction) for f in GATES}
    extrema = {f: ([], []) for f in GATES}
    counts = {f: {p: [0, 0] for p in (24, 53, 113)} for f in GATES}
    mismatch = {f: [] for f in GATES}
    tiny = 2 << fraction
    for f, word, out, lo, hi in finite(fraction) if stream is None else stream:
        bits[f][word] = out
        j = out & 32767
        i = word & 32767
        negative = int(bool(word & SIGN))
        if f in ("silu", "gelu") and i < tiny:
            check(j == (i+1-negative)//2, "small-input rule")
        for bucket, emin in zip(extrema[f], (None, 1-fmt.bias), strict=True):
            p = first_safe(fmt, j, lo, hi, emin)
            bucket.append((p, word, out))
        for p, e in ((24, -126), (53, -1022), (113, -16382)):
            u, v = (fmt.intermediate(a, p, e) for a in (lo, hi))
            check(u == v, ("insufficient intermediate proof", f, word, p))
            if j != u:
                counts[f][p][int(i >= tiny)] += 1
                mismatch[f].append([p, word, out, u | (word & SIGN)])
    result = {}
    for f, (wide, same) in extrema.items():
        check(len(wide) == len(same) == 2*fmt.infinity, "missing words")
        result[f] = dict(unbounded=summary(wide, fraction), same_minimum=summary(same, fraction),
                         mistakes=counts[f], examples=mismatch[f][:4],
                         digest=sha256(pack("<65536H", *bits[f])).hexdigest())
    return result, bits
