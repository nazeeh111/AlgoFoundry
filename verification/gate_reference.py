"""Independent reference for the activation and double-rounding claims.

Uses decimal exp and a positive integral series. The primary labeler
uses dyadic interval arithmetic and an alternating series. Rounding here
is by neighboring values and distances to midpoints, with no call to
the discovery library, generating code or its format implementation.
"""
from bisect import bisect_left
from collections import Counter
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from functools import lru_cache
from hashlib import sha256
from math import isqrt
from struct import pack

D = 10**210
REL = 10**228
METHODS = ("silu", "gelu", "mish")


def require(v, desc):
    if not v:
        raise ArithmeticError(desc)


def series(d):
    """Floor a scaled alternating arctangent series with a full rounding allowance."""
    power, m, s = d, 1, 0
    while power*m < D:
        v = D//(power*m)
        s += v if m % 4 == 1 else -v
        power *= d*d
        m += 2
    return s-m, s+m


@lru_cache(None)
def factor():
    # pi/4 = 2 arctan(1/2) - arctan(1/7). Both angles lie in the first quadrant.
    a, b = series(2)
    c, d = series(7)
    lower, upper = 8*a-4*d, 8*b-4*c
    require(3*D < lower < upper < 4*D, "pi")
    return isqrt(D**3//(2*upper)), 1+isqrt(D**3//(2*lower))


def expo(t):
    # Decimal.exp rounds the exact exponential to nearest at the working
    # precision. At 236 significant decimal digits 10^-228 is conservative.
    require(t.is_finite(), "non-finite exponent")
    n, d = t.exp().as_integer_ratio()
    return n*(REL-1), n*(REL+1), d*REL


def weights(t):
    """Bound both gates as monotone rational functions of exp(t)."""
    a, b, den = expo(t)
    left, right = (den+a)**2, (den+b)**2
    return ((a*D//(den+a), 1+b*D//(den+b)),
            ((left-den**2)*D//(left+den**2), 1+(right-den**2)*D//(right+den**2)))


def cdf(m, t):
    # Phi(t) = 1/2 + phi(t) * (t+t^3/3+t^5/15+...).
    # After the next ratio drops below 1/2 the omitted sum is
    # bounded by twice its first term. No alternating cancellation.
    u, v = t.as_integer_ratio()
    n2, d2 = u*u, v*v
    a, b, lo, hi = m, m, m, m
    k = 3
    while True:
        a = a*n2//(k*d2)
        b = 1+b*n2//(k*d2)
        if b <= 2 and 2*n2 <= k*d2:
            hi += 2*b
            break
        lo += a
        hi += b
        k += 2
    # Exact exponent, since even the smallest squared bfloat16
    # has fewer than 236 decimal significant digits.
    t2 = t*t/2
    h, r = t2.as_integer_ratio()
    require(2*h*d2 == n2*r, "inexact argument to exp")
    f, g, den = expo(-t2)
    c, d = factor()
    return D//2+c*f*lo//(D*den), D//2+1+d*g*hi//(D*den)


def reference(m):
    """Enclose magnitudes on both sides. m is the exact nonnegative input times D."""
    if m == 0:
        return [((0, 0), (0, 0))]*3
    error = D//(1 << 158)+1
    edge = ((m-error, m), (0, error))
    if m >= 256*D:
        return [edge]*3
    t = Decimal(m)/D
    u, v = t.as_integer_ratio()
    require(u*D == m*v, "inexact input")
    (p, q), (j, k) = weights(t)
    (r, s), (l, n) = weights(-t)

    def times(a, b):
        return a*m//D, 1+b*m//D
    gelu = edge
    if m < 16*D:
        a, b = cdf(m, t)
        gelu = times(a, b), times(D-b, D-a)
    return [(times(p, q), times(r, s)), gelu, (times(j, k), times(l, n))]


def values(frac):
    """All positive finite words and a virtual overflow neighbor, in order."""
    step = D >> (133 if frac == 7 else 24)
    a = [0]
    for exponent in range(255 if frac == 7 else 31):
        for _ in range(1 << frac):
            a.append(a[-1]+step)
        if exponent:
            step *= 2
    require(a[-1] == (D << (128 if frac == 7 else 16)), "virtual neighbor")
    return a


def nearest(q, grid):
    require(0 <= q < grid[-1], "range")
    j = bisect_left(grid, q)
    if not j:
        return 0
    left, right = q-grid[j-1], grid[j]-q
    return j-1 if left < right or (left == right and j & 1) else j


def lg(x):
    """floor(log2(x/D)), for a positive scaled integer."""
    require(x > 0, "exact midpoint or invalid enclosure")
    e = x.bit_length()-D.bit_length()
    return e-int((x << max(0, -e)) < (D << max(0, e)))


def safe(frac, word, lo, hi, grid):
    """Smallest higher precision excluding ties at both neighboring midpoints.

    An even word keeps a tie. At an odd word, half a spacing at
    intermediate precision p is 2^(e-p) on the relevant side.
    Bound this for both endpoint distances, requiring agreement.
    """
    initial = frac+2
    wide, bounded = initial, initial
    if word & 1:
        for step in (-1, 1):
            mid = (grid[word]+grid[word+step])//2
            e = lg(mid)
            if step == 1 and (mid << max(-e, 0)) == (D << max(e, 0)):
                e -= 1
            distances = (lo-mid, hi-mid) if step == -1 else (mid-hi, mid-lo)
            for exponent in (e, max(e, -126 if frac == 7 else -14)):
                # At a power-of-two distance, allow the exact boundary
                # to go either way. The reported threshold must be stable.
                a, b = distances
                code = lg(a)
                equal = int((a << max(0, -code)) == (D << max(0, code)))
                j = max(initial, exponent-code+equal)
                require(j == max(initial, exponent-lg(b)), ("uncertain tie", frac, word))
                if exponent == e:
                    wide = max(wide, j)
                bounded = max(bounded, j)
    return wide, bounded


def audit(frac):
    grid = values(frac)
    end = len(grid)-1
    outputs = {f: [end+(1 << (frac-1))]*65536 for f in METHODS}
    logs = {f: [] for f in METHODS}
    for y in outputs.values():
        y[end], y[end+32768] = end, 32768
    with localcontext() as c:
        c.prec = 236
        c.rounding = ROUND_HALF_EVEN
        for i in range(end):
            for f, pair in zip(METHODS, reference(grid[i]), strict=True):
                for sign, (lo, hi) in enumerate(pair):
                    w = nearest(lo, grid)
                    require(0 <= lo <= hi and nearest(hi, grid) == w, ("ambiguous output", f, i, sign))
                    a, b = safe(frac, w, lo, hi, grid)
                    x, v = i+sign*32768, w+sign*32768
                    outputs[f][x] = v
                    logs[f].append((x, v, a, b))
    return outputs, logs


def check_report(frac, data, report):
    expected, records = audit(frac)
    for f in METHODS:
        r = report[f]
        require(expected[f] == data[f], ("wrong compiled function", f))
        h = sha256(pack("<65536H", *expected[f])).hexdigest()
        require(h == r["digest"], ("wrong truth digest", f))
        failures = {24: [0, 0], 53: [0, 0], 113: [0, 0]}
        for x, _, u, v in records[f]:
            for p in failures:
                if p < (v if p == 24 and frac == 7 else u):
                    failures[p][int((x & 32767) >= 2 << frac)] += 1
        require({int(k): v for k, v in r["mistakes"].items()} == failures, "wrong counts")
        for field, j in (("unbounded", 2), ("same_minimum", 3)):
            hist = Counter(row[j] for row in records[f])
            require(dict(r[field]["histogram"]) == hist, ("wrong precision distribution", f))
            for key in ("all", "rest"):
                group = [row for row in records[f] if key == "all" or
                         (row[0] & 32767) >= 2 << frac]
                mx = max(row[j] for row in group)
                ties = [list(row[:2]) for row in group if row[j] == mx]
                require(r[field][key] == [mx, len(ties), ties[0]], ("incorrect extremum", f, key))
        print("verified", frac, f, len(expected[f]), "words", r["unbounded"]["all"])
