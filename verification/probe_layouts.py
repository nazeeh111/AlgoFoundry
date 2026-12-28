"""Exhaustive small lower sets, pricing and decoding, including negative controls."""
from collections import Counter
from math import comb, prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.probe_layouts import Grid, identify, paired_margins, profile


def require(ok, reason):
    if not ok:
        raise ArithmeticError(reason)


def rows(g, hidden):
    """Literal lengths in physical row order, including the two long arms."""
    L = g.q//2
    V = L + 3*g.m//2+2-6*g.d
    columns = []
    for X in range(1 << g.d):
        u = X.bit_count()
        h = 6*g.d-3*u+int(X == 0)
        if hidden and X & hidden == hidden:
            h += 1 if u % 2 else -1
        columns.append((L, h, V))
        require(L > h > 1 and V > 2, "height")
        bits = X
        while bits:
            require(columns[X ^ (bits & -bits)][1] >= h, "nonlower")
            bits &= bits-1
    return columns


def count(s, A, u, v):
    total = 0
    for X, (L, h, V) in enumerate(s):
        if X & A:
            continue
        total += len(range(0, L, u)) + len(range(v, V, v))
        if v == 1:
            total += len(range(u, h, u))
    return total


def direct(d, m):
    g = Grid(d, m)
    empty = rows(g, None)
    hits = Counter()
    trials = ([(1,v) for v in (2,3,4,6,11)] + [(t,1) for t in range(1,20)]
              + [(3,3),(7,2),(4,5),(2,6),(g.q,g.q)])
    for D in g.choices():
        s = rows(g, D)
        require(sum(L+h+V-2 for L,h,V in s) == g.cells, "cell count")
        for a, b in ((1,2), (2,1)):
            require(count(s, 0, a, b)*2 > g.capacity, "affordable arm")
        fits = []
        for A in range(1 << d):
            c = count(s, A, 1, 1)
            if c << A.bit_count() <= g.capacity:
                fits.append((c,A))
            # An out-of-model control. A column shorter than the offset
            # occupies just the first intersecting tile.
            def shifted(table, offset, period):
                return sum(1+len(range(offset, h, period)) for i, (_, h, _) in enumerate(table)
                           if i & A == 0)
            offset, period = 6*d-3*m-1, 1 << (6*d+1).bit_length()
            require(shifted(empty, offset, period)-shifted(s, offset, period) == int(not (A&D)),
                    "shifted sensor")
            hits["fixed_shift"] += 1
            if d == 4 and A == 1:
                require(shifted(empty, 1, 4)-shifted(s, 1, 4) == int(not (A&D)), "short shift")
                hits["short_shift"] += 1
            for u,v in trials:
                val = count(s, A, u, v)
                h = g.price(D, g.shape(A, u, v))
                require(val == h, (d,m,D,A,u,v,val,h))
                if v != 1 or u % 2 == 0:
                    require(val == count(empty, A, u, v), "observable discrepancy")
                if u == v == 1:
                    require(val == count(empty, A, u, v)-int(A == (g.mask ^ D)), "price")
                hits["measurements"] += 1
        fits.sort()
        require(fits[0] == (g.target, g.mask ^ D)
                and fits[1][0] == ((2*g.q-3) << m)+1, "optimum and gap")

        def query(t):
            A = sum(1 << i for i, r in enumerate(t[:-2]) if r > 1)
            return count(s, A, *t[-2:])

        recovered, calls = identify(g, query)
        require(recovered == g.shape(g.mask ^ D), "decoded wrong layout")
        hits["pools"] += calls
        hits["grids"] += 1
    return hits


def zeta(values):
    """Counts at every assignment of widths one and two."""
    out = list(values)
    stride = 1
    while stride < len(out):
        for k in range(0, len(out), 2*stride):
            for j in range(k, k+stride):
                out[j+stride] += out[j]
        stride *= 2
    return out[::-1]


def tight():
    cnt = 0
    for d in range(1,9):
        q = 1 << d
        for T in range(1,q):
            f, g = paired_margins(d, T, 7)
            for s in (f, g):
                for X, u in enumerate(s):
                    require(u >= 0, "negative height")
                    y = X
                    while y:
                        require(u <= s[X ^ (y & -y)], "increasing height")
                        y &= y-1
            a, b = zeta(f), zeta(g)
            k = T.bit_count()
            require(all(a[j]-b[j] == -7*(j == T) for j in range(q)), "unexpected price")
            require(a[0] == b[0] == 7*((1 << (d-1))*(k+2)-(1 << (k-1))), "mass")
            require(a[T]+7 == b[T] == 7*((k+1) << (d-k)), "relative bound")
            cnt += 1
    print("paired tables", cnt, flush=True)


def cases():
    totals = Counter()
    for d in range(4,15):
        for m in range(2,d-1,2):
            q = Grid(d, m)
            support = 0
            for D in q.choices():
                support += 1
                ticks = []
                s, t = identify(q, lambda w: q.price(D, w), ticks)
                require(s == q.shape(q.mask ^ D) and t == len(ticks), "decoding")
                require(q.price(D,s)*prod(s) == q.capacity and q.price(D,s) == q.target,
                        "cost or entries")
                require(t <= m*(((d+m-1)//m-1).bit_length()+2)-1, "test budget")
                for A, a, h in ticks:
                    if a == 3:
                        b, e = profile(d, m, q.q, A.bit_count(), a, 1)
                        require(e == 1 << (q.k-A.bit_count()-1) and h in (b, b+e), "signal")
                totals["calls"] += t
            require(support == comb(d,m), "missing instance")
            totals["cases"] += support
    print(dict(totals), flush=True)


if __name__ == "__main__":
    total = Counter()
    for d, m in ((4,2), (5,2), (6,2), (6,4)):
        total.update(direct(d,m))
    print("literal", dict(total), flush=True)
    tight()
    cases()
