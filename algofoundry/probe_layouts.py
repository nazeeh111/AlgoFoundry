"""Pricing a family of finite lower sets with a single hidden optimum."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from math import comb, prod


def ceiling(n, width):
    return (n+width-1)//width


def check(ok, message):
    if not ok:
        raise ValueError(message)


@lru_cache(maxsize=4096)
def profile(d, m, q, j, a, b):
    """Return public baseline and signed increment on avoiding the m axes."""
    k = d-m
    n = d-j
    L = q//2
    V = L+3*m//2+2-6*d
    # The special second row replaces its one-cell stub when b == 1.
    base = (ceiling(L, a) + ceiling(V, b)-1 - (b == 1)) << n
    if b != 1:
        return base, 0
    base += sum(comb(n, i)*ceiling(6*d-3*i+(i == 0), a) for i in range(n+1))
    if j > k or a % 2 == 0:
        return base, 0
    if a == 1:
        return base, -int(j == k)
    t = k-j
    effect = 0
    for i in range(t+1):
        h = 6*d - 3*(m+i)
        effect += comb(t, i)*(ceiling(h + (1 if i%2 else -1), a) - ceiling(h, a))
    return base, effect


@dataclass(frozen=True)
class Grid:
    """d binary axes followed by the two axes of a staircase."""
    d: int
    m: int
    scale: int = 0

    def __post_init__(self):
        check(all(type(v) is int for v in (self.d, self.m, self.scale)), "integers required")
        check(2 <= self.m <= self.d-2 and self.m % 2 == 0, "need even m in [2,d-2]")
        check(self.scale >= 0, "negative scale")

    @property
    def q(self):
        return 1 << ((32*self.d-1).bit_length() + self.scale)

    @property
    def k(self):
        return self.d - self.m

    @property
    def mask(self):
        return (1 << self.d)-1

    @property
    def capacity(self):
        return self.q << self.d

    @property
    def cells(self):
        return self.capacity - 3*self.k*(1 << (self.d-1)) + 1

    @property
    def target(self):
        return self.q << self.m

    def choices(self):
        for axes in combinations(range(self.d), self.m):
            yield sum(1 << i for i in axes)

    def valid(self, D):
        check(type(D) is int and 0 < D <= self.mask and D.bit_count() == self.m,
              "expected the m unblocked axes as a bit mask")

    def price(self, D, sides):
        """Count entries at arbitrary positive integer widths."""
        self.valid(D)
        check(len(sides) == self.d+2 and all(type(x) is int and x > 0 for x in sides),
              "invalid trial widths")
        A = sum((s > 1) << i for i, s in enumerate(sides[:-2]))
        base, increment = profile(self.d, self.m, self.q, A.bit_count(), *sides[-2:])
        return base + (increment if A & D == 0 else 0)

    def shape(self, A, a=1, b=1):
        check(type(A) is int and 0 <= A <= self.mask, "invalid set of doubled axes")
        return tuple(1+((A >> i) & 1) for i in range(self.d)) + (a, b)


def identify(grid, query, record=None):
    """Only grid metadata and the returned occupied counts enter this algorithm."""
    found = 0
    calls = 0

    def intersects(A):
        nonlocal calls
        j = A.bit_count()
        if A == 0:
            return False
        if j > grid.k:
            return True
        a = 3 if j < grid.k else 1
        base, effect = profile(grid.d, grid.m, grid.q, j, a, 1)
        check(effect != 0, "invalid group test")
        h = query(grid.shape(A, a))
        check(type(h) is int and h in (base, base+effect), "inconsistent measurement")
        calls += 1
        if record is not None:
            record.append((A, a, h))
        return h == base

    # Disjoint initial pools of size at most ceil(d/m).
    width = ceiling(grid.d, grid.m)
    for start in range(0, grid.d, width):
        pool = ((1 << min(width, grid.d-start))-1) << start
        while found.bit_count() < grid.m and intersects(pool):
            block = pool
            while block.bit_count() > 1:
                first, rest = 0, block
                for _ in range(block.bit_count()//2):
                    first |= rest & -rest
                    rest &= rest-1
                block = first if intersects(first) else rest
            found |= block
            pool ^= block
    grid.valid(found)
    return grid.shape(grid.mask ^ found), calls


def paired_margins(d, T, delta=1):
    """Minimizers of both size inequalities for an isolated binary discrepancy."""
    check(type(d) is int and d > 0 and type(T) is int and 0 < T < (1 << d)
          and type(delta) is int and delta > 0, "invalid parameters")
    D = (1 << d)-1-T
    k = T.bit_count()
    f, g = [], []
    for X in range(1 << d):
        j = (X & T).bit_count()
        u = (k-j+1)*delta
        f.append(u - delta*int(X & D == D and j%2 == 0))
        g.append(u - delta*int(X & D == D and j%2 == 1))
    return f, g


def demo(d, m, hidden):
    grid = Grid(d, m)
    grid.valid(hidden)
    oracle = lambda sides: grid.price(hidden, sides)
    log = []
    solution, cost = identify(grid, oracle, log)
    h = oracle(solution)
    check(h == grid.target and prod(solution)*h == grid.capacity, "suboptimal output")
    return dict(axes=d, omitted=m, possible=comb(d, m), cells=grid.cells,
                budget=grid.capacity, entries=h, widths=solution,
                count_queries_before_output=cost, final_verification=1,
                dyadic_worst_case=comb(d,m)-1, measurements=log)


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("d", type=int, help="number of binary axes")
    parser.add_argument("marked", type=int, nargs="+", help="distinct zero-based marked axes")
    arg = parser.parse_args()
    check(all(0 <= x < arg.d for x in arg.marked) and len(set(arg.marked)) == len(arg.marked),
          "indices must be distinct and in range")
    print(json.dumps(demo(arg.d, len(arg.marked), sum(1 << x for x in arg.marked)), indent=2))
