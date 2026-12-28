"""Second, independent exact check for the finite part of the slot theorem.

This program never imports the main calculation. It carries a sliding
window of cumulative Pascal rows. It expands every changed axis instead
as a choice between a forced zero and an unrestricted bit of weight n.
The remaining products are evaluated as packed integers with no carries.
"""
from collections import Counter, deque
from itertools import combinations, combinations_with_replacement
from math import comb, prod


def verify(test, detail):
    if not test:
        raise ValueError(detail)


class Pascal:
    """Lazily extend one row of cumulative counts in either direction."""

    def __init__(self, n, previous, center):
        self.n = n
        self.lo, self.hi = center - 1, center
        self.values = {}
        for i in (self.lo, self.hi):
            if n < 4:
                self.values[i] = sum(comb(n, t) for t in range(i + 1))
            else:
                self.values[i] = previous(i) + previous(i - 1)

    def __call__(self, j):
        if j < 0:
            return 0
        if j >= self.n:
            return 2**self.n
        v = self.values
        while self.lo > j:
            i = self.lo + 1
            layer = v[i] - v[i - 1]
            v[i - 2] = v[i - 1] - layer * i // (self.n + 1 - i)
            self.lo -= 1
        while self.hi < j:
            i = self.hi
            layer = v[i] - v[i - 1]
            v[i + 1] = v[i] + layer * (self.n - i) // (i + 1)
            self.hi += 1
        return v[j]


def changes():
    for c in range(1, 6):
        for m in range(1, c + 1):
            for ks in combinations_with_replacement(range(1, c + 1), m):
                if sum(ks) == c:
                    ns = [2**(k - 1) for k in ks]
                    # coefficient of (1+z)^j from prod_i (1 + n_i(1+z))
                    sums = [sum(prod(t) for t in combinations(ns, j))
                            for j in range(m + 1)]
                    yield c, m, ks, sums, prod(2*n + 1 for n in ns)


def packed(d, r, h):
    """Every coefficient and even their sum are below base."""
    count = 0
    base = 1 << (d + 1)
    mask = (1 << (r * (d + 1))) - 1
    # Change two triples into three pairs at a time using exact division.
    threes = d // 3
    if (d - 3*threes) % 2:
        threes -= 1
    twos = (d - 3*threes) // 2
    x, y = base + 2, 2*base + 3
    value = x**twos * y**threes
    while threes >= 0:
        if twos + 2*threes > 5:
            total = (value & mask) % (base - 1)
            verify(total > h, ("packed", d, r, twos, threes, total))
            count += 1
        if threes < 2:
            break
        value, remainder = divmod(value, y*y)
        verify(remainder == 0, ("division", d, threes))
        value *= x*x*x
        threes -= 2
        twos += 3
    return count


def run():
    counts = Counter()
    profiles = list(changes())
    verify(len(profiles) == 18, "profile enumeration")
    window = deque(maxlen=11)
    products = deque([1, 2, 3], maxlen=3)
    power, r = 1, 1
    for d in range(30000):
        row = Pascal(d, window[0] if window else None, r)
        window.appendleft(row)
        if d < 3:
            continue
        best = min(5*products[0], 3*products[1], 2*products[2])
        products.append(best)
        while power*2 <= best:
            power *= 2
        h = power - 1
        while row(r) < h:
            r += 1
        while row(r - 1) >= h:
            r -= 1
        if d == 3:
            continue
        counts["dimensions"] += 1
        if d <= 60 or d % 1000 == 0:
            verify(row(r) - row(r-1) == comb(d, r), ("Pascal", d, r))
        complete = [col(r - 1) for col in window]
        top = h - complete[0]
        omitted = row(r) - h
        degree = -((-top*r) // d)
        for c, m, ks, terms, gain in profiles:
            if c + m > d:
                continue
            floor = sum(t * complete[c+m-j] for j, t in enumerate(terms))
            if c == 5:
                verify(floor > h, ("boundary", d, ks))
                counts["boundary"] += 1
            else:
                left = max(0, top - degree*c, window[c](r) - complete[c] - omitted)
                verify(floor + terms[m] * left > h
                       or gain * (complete[c] + left) > h * 2**m,
                       ("changed", d, ks))
                counts["changed"] += 1
        if 1000*r < 227*d or (best - h) * 2**(d // 80) <= best:
            counts["direct"] += 1
            counts["packed"] += packed(d, r, h)
    print(dict(sorted(counts.items())))
    verify(counts == {"boundary": 209945, "changed": 329941, "dimensions": 29996,
                      "direct": 219, "packed": 5105}, "coverage")


if __name__ == "__main__":
    run()
