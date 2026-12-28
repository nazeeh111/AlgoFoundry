"""Exact error budgets for binomial sensor selection.

A plan prescribes which adjacent weight ratios must be exact. Other
ratios vary independently within a factor 1+eta in either direction.
A larger robustness radius is better. Ties do not certify a winner.
This model concerns error in the ratios, with exact subsequent sums.
"""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from math import comb


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def positive(n):
    return type(n) is int and n > 0


def influence(n):
    """n integer weights in index order. O(n) growing-integer operations."""
    check(positive(n), "n must be a positive integer")
    w = [1]
    c = 1
    for i in range(1, n):
        c = c*(n-i+1)//i
        w.append((c << i)-w[-1])
    return w


def worst(n, s, H=2):
    """Return the half-open worst band and sharp eta for any s errors."""
    check(positive(n) and positive(s) and s <= n and positive(H), "invalid problem")
    w = influence(n)
    left, stop = 0, n
    while stop-left > s:
        if w[left] < w[stop-1]:
            left += 1
        else:
            stop -= 1
    return (left, stop), Fraction(1, H*sum(w[left:stop]))


@dataclass(frozen=True)
class Plan:
    """Keep [left,stop) exact. Outside this band the ratios can vary."""
    n: int
    left: int
    stop: int
    H: int
    mass: int
    shift: int

    @property
    def protected(self):
        return self.stop-self.left

    @property
    def polynomial(self):
        """Safe iff a eta^2 + b eta - 1 < 0. (0,0) means always safe."""
        h, u, x = self.H, self.mass, self.shift
        if x < 0:
            return h*(u+x), h*u-1
        return h*x, h*u

    def safe(self, eta):
        check(type(eta) in (int, Fraction) and eta >= 0, "use a nonnegative exact error")
        p, q = eta.numerator, eta.denominator
        a, b = self.polynomial
        return (a*p+b*q)*p < q*q

    def decimal(self, precision=10):
        """Rounded for display only. Use safe for decisions."""
        check(positive(precision), "precision")
        a, b = self.polynomial
        if not (a or b):
            return Decimal("Infinity")
        with localcontext() as ctx:
            ctx.prec = precision+8
            x = 2/(Decimal(b)+Decimal(b*b+4*a).sqrt())
            ctx.prec = precision
            return +x


def _band(n, left, stop, H, A, B):
    r = n-stop
    x = 0
    if A and B and (stop-left) % 2:
        x = A if r % 2 else -min(A,B)
    return Plan(n, left, stop, H, A+B, x)


def frontier(n, H=2):
    """Best plans from all exact to all inexact, O(n) integer operations.

    Equal endpoints occur at even distance. Either removal leaves
    an even number of protected positions, with the same threshold.
    """
    check(positive(n) and positive(H), "invalid problem")
    w = influence(n)
    l, r, a, b = 0, n, 0, 0
    yield _band(n,l,r,H,a,b)
    while l < r:
        if l+1 == r:
            yield _band(n,0,0,H,0,a+b+w[l])
            return
        if w[l] < w[r-1]:
            a += w[l]
            l += 1
        else:
            b += w[r-1]
            r -= 1
        yield _band(n,l,r,H,a,b)


def protect(n, exact, H=2):
    """Maximize the allowed error with exactly this many protected steps."""
    check(positive(n) and type(exact) is int and 0 <= exact <= n, "invalid protection count")
    return next(p for p in frontier(n,H) if p.protected == exact)


def minimum(n, eta, H=2):
    """Fewest exact ratios needed for a strict win on every allowed panel."""
    selected = None
    for p in frontier(n,H):
        if not p.safe(eta):
            break
        selected = p
    return selected


def transport(row):
    """Exact signed response of each earlier order for a possibly inexact row."""
    check(len(row) >= 2 and all(type(x) in (int,Fraction) and x > 0 for x in row),
          "positive rational weights required")
    return [sum((-1)**(i-j)*comb(i,j)*row[i] for i in range(j,len(row)))
            for j in range(len(row))]


def indicator(row, H=2):
    """Largest rival contribution divided by the isolated unit final signal.

    Values below one certify strict correctness. For a value >= 1,
    witness() supplies local traces attaining this comparison. Earlier
    terms can also weaken the measured target, so the actual ratio of
    observed magnitudes on other inputs can exceed this indicator.
    """
    check(positive(H), "positive integer amplitude required")
    c = transport(row)
    return Fraction(H*sum(map(abs,c[:-1])),c[-1])


def invert(signals):
    """Forward differences construct local traces from desired responses."""
    v = list(signals)
    out = []
    while v:
        out.append(v[0])
        v = [b-a for a,b in zip(v,v[1:])]
    return out


def witness(row, H=2):
    """A rival and a target as two ordinary local integer traces."""
    check(positive(H), "positive integer amplitude required")
    c = transport(row)
    rival = invert([H if v >= 0 else -H for v in c[:-1]] + [0])
    target = [0]*(len(row)-1) + [1]
    return rival, target


def aligned(n, allowed, eta):
    """Both endpoint rows used by the proof. The index signs alternate by position."""
    check(positive(n) and type(eta) in (int,Fraction) and eta >= 0, "invalid problem")
    active = frozenset(allowed)
    check(active and all(type(x) is int and 0 <= x < n for x in active), "invalid support")
    rho = 1+Fraction(eta)
    for orientation in (-1,1):
        b = Fraction(1)
        row = [b]
        for i in reversed(range(n)):
            if i in active:
                b *= rho**(orientation if i%2 == 0 else -orientation)
            row.append(b*comb(n,i))
        yield tuple(reversed(row))


def fixed_safe(n, allowed, eta, H=2):
    """Test arbitrary prescribed positions in O(n) rational operations.

    Above the small interval justified in the proof, use a failing witness
    at a smaller error. Do not extrapolate the corner reduction.
    """
    check(positive(n) and positive(H) and type(eta) in (int,Fraction) and eta>=0,
          "invalid problem")
    active = frozenset(allowed)
    check(all(type(x) is int and 0 <= x < n for x in active), "invalid support")
    if not active:
        return True
    weights = influence(n)
    mass = sum(weights[i] for i in active)
    if len(active)==1:
        return eta*mass*H < 1
    if eta > Fraction(1,H*mass-1):
        return False
    # For an aligned endpoint row the absolute contributions add.
    # b is the accumulated coefficient distortion strictly to the right.
    rho = 1+Fraction(eta)
    for parity in (0,1):
        b = Fraction(1)
        leakage = 0
        for i in reversed(range(n)):
            if i not in active:
                continue
            new = b*rho if i%2 == parity else b/rho
            leakage += weights[i]*abs(new-b)
            b = new
        if H*leakage >= 1:
            return False
    return True


if __name__ == "__main__":
    from argparse import ArgumentParser
    p = ArgumentParser(description=__doc__)
    p.add_argument("n", type=int)
    p.add_argument("--amplitude", type=int, default=2)
    p.add_argument("--errors", type=int, default=1)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--protect", type=int)
    group.add_argument("--eta", type=Fraction)
    a = p.parse_args()
    interval, radius = worst(a.n,a.errors,a.amplitude)
    print("worst error band [start, stop)", *interval)
    print("sharp factor increment", radius)
    plan = (minimum(a.n,a.eta,a.amplitude) if a.eta is not None
            else protect(a.n, a.protect or 0, a.amplitude))
    print("exact band [start, stop)", plan.left, plan.stop)
    print("protected ratios", plan.protected)
    if plan.protected == plan.n:
        print("all ratios exact, no finite error threshold")
    else:
        print("threshold equation a eta^2 + b eta - 1 = 0, coefficients", *plan.polynomial)
        print("threshold (display only)", plan.decimal(14))
