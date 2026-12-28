"""Synthesize a signed reduction from exact zero/nonzero observations.

At length n+1 the synthesized code advances one coefficient by a
rational transition P/Q. P and Q are learned integer polynomials of
(length minus one, position, left setting, right setting). Parameters
are in the order returned by terms(). No training archive is an input
to a deployed reduction. Standard library only.
"""
from fractions import Fraction
from itertools import combinations_with_replacement
from math import gcd, lcm, prod


def require(ok, message):
    if not ok:
        raise ValueError(message)


def terms(order):
    """Graded monomial order with the constant first."""
    for degree in range(order+1):
        yield from combinations_with_replacement(range(4), degree)


def basis(context, order):
    return [prod(context[i] for i in v) for v in terms(order)]


def primitive(row):
    divisor = gcd(*row)
    if not divisor:
        return row
    if next(v for v in row if v) < 0:
        divisor = -divisor
    return [v//divisor for v in row]


def validate(rule):
    require(type(rule) is dict and rule.keys() == {"order", "weights"}, "bad program")
    order = rule["order"]
    weights = rule["weights"]
    require(type(order) is int and 0 <= order <= 3 and type(weights) is list
            and len(weights) == 2*len(list(terms(order)))
            and all(type(t) is int for t in weights) and any(weights)
            and weights == primitive(weights), "invalid transition")
    return rule


def transition(rule, context):
    a = basis(context, rule["order"])
    width = len(a)
    w = rule["weights"]
    return (sum(v*t for v, t in zip(a, w[:width], strict=True)),
            sum(v*t for v, t in zip(a, w[width:], strict=True)))


def coefficients(rule, n, p, q):
    """Coefficients up to scale. None denotes an undefined or nonpositive step."""
    validate(rule)
    require(type(n) is int and n >= 0 and type(p) is type(q) is int and p*q > 0
            and p > 0, "invalid field")
    row = [Fraction(1)]
    for i in range(n):
        a, b = transition(rule, (n, i, p, q))
        if a*b <= 0:
            return None
        row.append(row[-1]*Fraction(a, b))
    scale = lcm(*(x.denominator for x in row))
    return tuple(int(x*scale) for x in row)


def score(row, signals):
    require(all(type(v) is int for v in signals), "integer signal required")
    if row is None:
        return None
    return sum(x*y for x, y in zip(row, signals, strict=True))


class Space:
    """Integer echelon rows. Kernel vectors are returned without a scale."""

    def __init__(self, width):
        self.width = width
        self.table = {}

    def add(self, row):
        require(len(row) == self.width, "row dimension")
        for pivot, old in sorted(self.table.items()):
            if row[pivot]:
                row = primitive([a*old[pivot]-b*row[pivot] for a, b in zip(row, old)])
        if not any(row):
            return False
        j = next(i for i, v in enumerate(row) if v)
        self.table[j] = primitive(row)
        return True

    def kernel(self):
        for j in range(self.width):
            if j in self.table:
                continue
            a = [Fraction(int(i == j)) for i in range(self.width)]
            for i, row in sorted(self.table.items(), reverse=True):
                a[i] = -sum((x*y for x, y in zip(a[i+1:], row[i+1:])), Fraction(0))/row[i]
            unit = lcm(*(v.denominator for v in a))
            yield primitive([int(x*unit) for x in a])


class Synthesizer:
    """Maintain all homogeneous constraints on each candidate degree.

    A cancelling pulse (+a,-b) certifies b*P - a*Q = 0. A prediction
    that fails is repaired at that same position before moving on.
    """

    def __init__(self, max_order=3):
        self.spaces = [Space(2*len(list(terms(d)))) for d in range(max_order+1)]
        self.observations = {}

    def dimensions(self):
        return [s.width - len(s.table) for s in self.spaces]

    def observe(self, context, left, right):
        require(context not in self.observations, "repeated context")
        self.observations[context] = (left, right)
        for d, model in enumerate(self.spaces):
            a = basis(context, d)
            model.add([right*v for v in a]+[-left*v for v in a])

    def select(self):
        for order, space in enumerate(self.spaces):
            rows = list(space.kernel())
            if not rows:
                continue
            # Consider a deterministic, small subset of the legal interpolants.
            pool = rows + [primitive([sum(a) for a in zip(*rows)])]

            def works(w):
                rule = dict(order=order, weights=w)
                return all(transition(rule, x)[1] for x in self.observations)

            def cost(w):
                return (sum(x != 0 for x in w), sum(abs(x) for x in w), tuple(w))

            valid = [w for w in pool if works(w)]
            if valid:
                return validate(dict(order=order, weights=min(valid, key=cost)))
            if any(not any(transition(dict(order=order, weights=w), x)[1] for w in rows)
                   for x in self.observations):
                continue
            # A nonzero denominator at one observed context excludes at
            # most len(rows)-1 values along the polynomial curve below.
            for t in range(2, (len(self.observations)+1)*len(rows)+4):
                w = primitive([sum(x*t**j for j, x in enumerate(a)) for a in zip(*rows)])
                if works(w):
                    return validate(dict(order=order, weights=w))
        raise ValueError("no available order fits the observations")


def pulses(limit):
    for total in range(2, limit+1):
        for a in range(1, total):
            b = total-a
            if gcd(a, b) == 1:
                yield a, b


def lesson(learner, program, context, query, predict=True):
    """Ask the current program first, then try small coprime pulses.

    query takes plain integer lists, not the program, basis or learner.
    Its one-bit answer is the only source of supervision.
    """
    n, i, p, q = context
    u, v = transition(program, context)
    proposal = None
    log = []

    def check(a, b):
        z = [0]*(n+1)
        z[i:i+2] = [a, -b]
        verdict = query(z, p, q)
        require(type(verdict) is bool, "only one bit is admissible")
        log.append([a, b, int(verdict)])
        return verdict

    if predict and u*v > 0:
        divisor = gcd(u, v)
        proposal = abs(u)//divisor, abs(v)//divisor
        if check(*proposal):
            learner.observe(context, *proposal)
            return program, log
    for a, b in pulses(2*n*max(p, q)):
        if (a, b) == proposal:
            continue
        if check(a, b):
            learner.observe(context, a, b)
            return learner.select(), log
    raise ValueError("no cancellation within the declared laboratory range")
