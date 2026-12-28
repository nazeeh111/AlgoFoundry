"""Certified two-read selection for bounded signed finite differences.

Each order has one nonzero integer response, of magnitude from one to H.
The input already stores vectors z[i] of forward differences at zero.
One read returns an entire vector. Read count excludes trace construction.
"""
from dataclasses import dataclass
from math import comb, isqrt


def require(value, message):
    if not value:
        raise ValueError(message)


def prime(n):
    """Trial division for the small public stencil sizes used here."""
    if type(n) is not int or n < 2:
        return False
    return n == 2 or (n%2 == 1 and all(n%j for j in range(3, isqrt(n)+1, 2)))


def distance(x, period):
    """Distance to the nearest multiple of the period."""
    v = x%period
    return min(v, period-v)


@dataclass(frozen=True)
class Plan:
    """Test with n=k*p. Read positions 0 and n."""
    k: int
    p: int
    H: int = 2

    def __post_init__(self):
        require(type(self.H) is int and self.H >= 2, "integer amplitude of at least two required")
        require(prime(self.k) and prime(self.p) and self.k != self.p
                and min(self.k, self.p) > self.H, "distinct primes above H required")

    @property
    def n(self):
        return self.k*self.p

    @property
    def scale(self):
        return pow(self.k, -1, self.p)

    @property
    def gap(self):
        return min(distance(h*self.scale, self.p) for h in range(1, self.H+1))

    @property
    def budget(self):
        return self.H*((1 << self.k)-2)//self.k

    @property
    def certified(self):
        if self.k > self.n.bit_length():
            return False
        return self.budget < self.gap

    @property
    def status(self):
        if self.certified:
            return "certified"
        if self.k <= 8*self.H+3:
            return "ambiguous residues"
        return "unresolved"

    def scores(self, first, last):
        """Scores on the observed pair, also usable for diagnostics."""
        require(len(first) == len(last) >= 2 and
                all(type(v) is int for x in (first, last) for v in x), "integer vectors required")
        sign = -1 if self.n%2 else 1
        t = self.scale
        return tuple(distance(t*(b-sign*a), self.p)
                     for a, b in zip(first, last, strict=True))

    def select(self, read):
        """Return a zero-based channel after exactly two reads on a certified plan.

        The caller supplies a valid difference array. Two observations cannot
        check whether every order of the hidden input satisfies the promise.
        A failed certificate stops before making a read.
        """
        require(self.certified, "no certificate for this plan")
        scores = self.scores(read(0), read(self.n))
        peak = max(scores)
        require(scores.count(peak) == 1, "observed tie contradicts the input promise")
        return scores.index(peak)

    def compile(self):
        """Prepare a selector once for repeated queries under the same promise.

        The returned function takes read(index). It checks lengths and
        ties, but trusts that the two vectors are integer difference rows.
        """
        require(self.certified, "no certificate for this plan")
        n, p, u = self.n, self.p, self.scale
        s = (-1)**n

        def pair(read):
            a, b = read(0), read(n)
            vs = [(u*(y-s*x))%p for x, y in zip(a, b, strict=True)]
            values = [min(t, p-t) for t in vs]
            require(len(values) >= 2, "at least two channels required")
            peak = max(values)
            require(values.count(peak) == 1, "observed tie contradicts the input promise")
            return values.index(peak)
        return pair

    def collision(self):
        """Describe two valid inputs with identical endpoint residues.

        Omitted orders are (1,0) on both. An entry (j,a) means (a,0)
        at order j on input A and (0,a) on input B.
        """
        require(self.status == "ambiguous residues", "no guaranteed collision")
        t = self.scale
        a = min(range(1, self.H+1), key=lambda h: distance(h*t, self.p))
        want = (-a*t)%self.p
        if 2*want > self.p:
            want -= self.p
        taps = sorted((comb(self.k, j)//self.k, j) for j in range(1, self.k))
        left = self.budget
        assignments = [(self.n, a)]
        for v, j in reversed(taps):
            left -= self.H*v
            # Leave a remainder in the interval of the smaller digits.
            digit = max(-self.H, (want-left+v-1)//v)
            want -= v*digit
            require(digit <= self.H and abs(want) <= left, "incomplete digit interval")
            if digit:
                assignments.append((self.p*j, (-1)**(self.k-j)*digit))
        require(want == left == 0, "invalid collision")
        return tuple(sorted(assignments))


def _digit_count(n, p):
    count = 1
    while n:
        n, digit = divmod(n, p)
        count *= digit+1
    return count


def support_four(n):
    """Zero borrows plus one borrow when subtracting a column from the order."""
    require(type(n) is int and n >= 1, "invalid order")
    # A lone borrow begins at a zero bit with a one immediately above it.
    return (1 << (n.bit_count()-1)) * (2+((n >> 1) & ~n).bit_count())


def exact_linear_cost(n):
    """Minimum reads over parallel exact linear residue summaries for H=2.

    Return cost and one attaining modulus. Check primes through sqrt(n)
    directly. For a larger prime that improves the best cost we must have
    n=a*p+b with (a+1)(b+1) below that cost.
    """
    require(type(n) is int and n >= 1, "invalid order")
    bound = isqrt(n)
    best = min((_digit_count(n, 3), 3), (support_four(n), 4))
    for p in range(5, bound+1, 2):
        if prime(p):
            best = min(best, (_digit_count(n, p), p))
    for a in range(1, min(bound, best[0]-2)+1):
        for b in range((best[0]-1)//(a+1)):
            p, rem = divmod(n-b, a)
            if rem == 0 and p > max(2, bound, b) and prime(p):
                best = min(best, ((a+1)*(b+1), p))
    return best


def report(k, p, H=2):
    plan = Plan(k, p, H)
    data = dict(order=plan.n, status=plan.status, scale=plan.scale, modulus=p, gap=plan.gap)
    if k <= 128:
        data["contamination_bound"] = plan.budget
    if H == 2:
        c, m = exact_linear_cost(plan.n)
        data["minimum_exact_linear_residue_reads"] = c
        data["attaining_modulus"] = m
    if plan.certified:
        data["reads"] = [0, plan.n]
    elif plan.status == "ambiguous residues":
        data["collision"] = plan.collision()
    return data


if __name__ == "__main__":
    from argparse import ArgumentParser
    from json import dumps
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("k", type=int)
    parser.add_argument("p", type=int)
    parser.add_argument("--amplitude", type=int, default=2)
    args = parser.parse_args()
    print(dumps(report(args.k, args.p, args.amplitude), indent=2))
