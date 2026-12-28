"""Integer deployment for the frozen log-ratio network."""
from math import isqrt, lcm
from fractions import Fraction
from algofoundry.cancellation import require

SCALE = 10**12


def divide(x, y):
    """Round to nearest, with ties away from zero."""
    return (1 if x >= 0 else -1)*((2*abs(x)+y)//(2*y))


def sigmoid(x):
    """Integer approximation of exp(x)/(1+exp(x)) by repeated squaring."""
    x = max(-32*SCALE, min(32*SCALE, x))
    v = SCALE+divide(x, 1 << 24)
    for _ in range(24):
        v = divide(v*v, SCALE)
    return min(SCALE-1, max(1, divide(SCALE*v, SCALE+v)))


def deploy(net, n, p, q, snap=False):
    w = net["weights"]
    unit = net["unit"]
    require(net["activation"] == "x_sqrt_1_plus_x2" and unit == 10**6
            and len(w) == 36 and all(type(a) is int and abs(a) < 100*unit for a in w),
            "invalid neural comparator")
    require(1 <= n <= 128 and p > 0 and q > 0, "setting")
    y = divide(SCALE*(q-p), p+q)
    row = [Fraction(1)]
    for i in range(n):
        x = divide(SCALE*(n-2*i-1), n+1)
        total = 0
        for j in range(0, len(w), 3):
            a = divide(w[j]*x+w[j+1]*y, unit)
            total += a*isqrt(SCALE*SCALE+a*a)*w[j+2]
        v = sigmoid(divide(total, unit*SCALE))
        if snap:
            maximum = 2*n*max(p, q)
            f = Fraction(v, SCALE).limit_denominator(maximum)
            f = max(Fraction(1, maximum), min(Fraction(maximum-1, maximum), f))
        else:
            f = Fraction(v, SCALE)
        row.append(row[-1]*f/(1-f))
    scale = lcm(*(x.denominator for x in row))
    return tuple(int(x*scale) for x in row)
