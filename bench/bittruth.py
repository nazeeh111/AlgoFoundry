"""Outward integer enclosures for binary16 and bfloat16 activation tables.

All interval endpoints are integers in units of 2^-640. No libm call
enters a target. The coefficient, Taylor and tail bounds are explained
in the paper. This module is separate from the compressor.
"""
from functools import lru_cache
from math import isqrt
from typing import NamedTuple

Q = 640
U = 1 << Q
SIGN = 1 << 15
FRACTIONS = (7, 10)
GATES = ("silu", "gelu", "mish")


def check(test, why):
    if not test:
        raise ArithmeticError(why)


def up(x, y):
    return -((-x)//y)


def ratio(n, d):
    return n*U//d, up(n*U, d)


def atan_unit(d):
    """arctan(1/d), alternating remainders bounded by the first omitted term."""
    den, i, lo, hi = d, 1, 0, 0
    while den*i <= U:
        if i % 4 == 1:
            lo += U//(i*den)
            hi += up(U, i*den)
        else:
            lo -= up(U, i*den)
            hi -= U//(i*den)
        i, den = i+2, den*d*d
    return lo-1, hi+1


@lru_cache(None)
def normalizer():
    a, b = atan_unit(5)
    c, d = atan_unit(239)
    l, h = 16*a-4*d, 16*b-4*c
    check(3*U < l < h < 4*U, "pi enclosure")
    return isqrt(U**3//(2*h)), 1+isqrt(U**3//(2*l))


def exp_neg(x):
    """Enclose exp(-x/U) for nonnegative x by halving, alternating and squaring."""
    check(x >= 0, "nonnegative exponential magnitude")
    if x >= 512*U:
        return 0, 1
    if not x:
        return U, U
    s = max(0, (x-1).bit_length()+4-Q)
    a, b, lo, hi = U, U, U, U
    k = 0
    while True:
        k += 1
        den = k << (Q+s)
        a = a*x//den
        b = up(b*x, den)
        if b <= 1:
            lo -= 1
            hi += 1
            break
        if k % 2:
            lo -= b
            hi -= a
        else:
            lo += a
            hi += b
    for _ in range(s):
        lo = max(lo, 0)**2 >> Q
        hi = min(U, up(hi*hi, U))
    return max(0, lo), min(U, hi)


def normal_tail(x):
    """Enclose Phi(-x/U) on [0,16). Integrate the exponential series."""
    check(0 <= x < 16*U, "normal series domain")
    # x^2/2 in units U. This is exact for all finite inputs in our formats.
    check(x*x % (2*U) == 0, "expected exact square")
    z = x*x//(2*U)
    a = b = lo = hi = x
    k = 0
    while True:
        k += 1
        a = a*z//(k*U)
        b = up(b*z, k*U)
        if b <= 1 and k*U >= z:
            lo -= 1
            hi += 1
            break
        if k % 2:
            lo -= up(b, 2*k+1)
            hi -= a//(2*k+1)
        else:
            lo += a//(2*k+1)
            hi += up(b, 2*k+1)
    c, d = normalizer()
    return max(0, U//2-up(hi*d, U)), min(U//2, U//2-(max(0, lo)*c//U))


def magnitudes(x):
    """Return bounds for each absolute value, in positive then negative input order."""
    if not x:
        return {f: ((0, 0), (0, 0)) for f in GATES}
    tiny = 1 << (Q-160)
    close = ((x-tiny, x), (0, tiny))
    if x >= 128*U:
        return {f: close for f in GATES}

    # Let t=exp(-|x|). Both gates can be evaluated by ratios on [0,1].
    a, b = exp_neg(x)
    sp = (x*U//(U+b), up(x*U, U+a))
    sn = (x*a//(U+a), up(x*b, U+b))

    def mp(t):
        return U*U+2*t*U

    def mn(t):
        return t*t+2*t*U

    pos = (x*mp(b)//(mp(b)+2*b*b), up(x*mp(a), mp(a)+2*a*a))
    neg = (x*mn(a)//(2*U*U+mn(a)), up(x*mn(b), 2*U*U+mn(b)))
    if x >= 16*U:
        g = close
    else:
        c, d = normal_tail(x)
        g = ((x*(U-d)//U, up(x*(U-c), U)), (x*c//U, up(x*d, U)))
    return {"silu": (sp, sn), "gelu": g, "mish": (pos, neg)}


def rne(y, shift):
    """Round y/2^shift to a nearest integer. Resolve midpoint ties to even."""
    n, r = divmod(y, 1 << shift)
    return n+int(r*2 > 1 << shift or r*2 == 1 << shift and n % 2)


class Format(NamedTuple):
    fraction: int

    @property
    def bias(self):
        return (1 << (14-self.fraction))-1

    @property
    def infinity(self):
        return SIGN-(1 << self.fraction)

    def decode(self, bits):
        e, t = divmod(bits, 1 << self.fraction)
        return ((int(e != 0) << self.fraction)+t) << (Q+max(1, e)-self.bias-self.fraction)

    def encode(self, y):
        k = max(y.bit_length()-1, Q+1-self.bias)
        return min(self.infinity, rne(y, k-self.fraction)+((k-Q+self.bias-1) << self.fraction))

    def intermediate(self, y, p, emin=None):
        """Round to a p-bit significand, with unbounded upper exponent."""
        k = max(y.bit_length()-1, 0 if emin is None else Q+emin)
        # y is already on the 2^-Q grid. Finer grids need no rescaling.
        s = max(k+1-p, 0)
        return self.encode(rne(y, s) << s)


def finite(fraction):
    check(fraction in FRACTIONS, "unsupported format")
    fmt = Format(fraction)
    for i in range(fmt.infinity):
        cases = magnitudes(fmt.decode(i))
        for f, pair in cases.items():
            for sign, (lo, hi) in zip((0, SIGN), pair, strict=True):
                w = fmt.encode(lo)
                check(0 <= lo <= hi and w == fmt.encode(hi), (f, i, sign, "ambiguous rounding"))
                yield f, i | sign, w | sign, lo, hi


def blank(fraction):
    fmt = Format(fraction)
    table = [fmt.infinity | (1 << (fraction-1))]*65536
    table[fmt.infinity] = fmt.infinity
    table[fmt.infinity | SIGN] = SIGN
    return table


def generate(fraction):
    rows = {f: blank(fraction) for f in GATES}
    for f, word, out, _, _ in finite(fraction):
        rows[f][word] = out
    return rows
