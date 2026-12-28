"""Check endpoint sensing using actual rows and exhaustive small alphabets.

The decoder is tested through its read interface. Zeroes of binomial
coefficients are computed by counting factors in factorials. Selection
and collision checks evaluate the original high-order observation.
"""
from collections import Counter
from itertools import product
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.endpoint import Plan, exact_linear_cost


def check(b, message):
    if not b:
        raise ArithmeticError(message)


def sieve(n):
    keep = bytearray([1])*(n+1)
    for i in range(2, n+1):
        if keep[i]:
            yield i
            for a in range(i*i, n+1, i):
                keep[a] = 0


def columns(n, m):
    """Legendre valuation updates, without the digit product formula."""
    p, threshold = (2, 2) if m == 4 else (m, 1)
    v = 0
    out = [0]
    for j in range(1, n+1):
        a, b = n+1-j, j
        while a%p == 0:
            v += 1
            a //= p
        while b%p == 0:
            v -= 1
            b //= p
        if v < threshold:
            out.append(j)
    return out


def all_costs(n):
    """Every prime through n. Stop counting at a known upper bound."""
    best = n+1
    for m in (4, *list(sieve(max(n, 3)))[1:]):
        # Before the first multiple of m in the numerator, all coefficients
        # are nonzero. Use this shortcut only for primes larger than two.
        if m != 4 and n%m+1 >= best:
            continue
        best = min(best, len(columns(n, m)))
    a, b = exact_linear_cost(n)
    check(best == a == len(columns(n, b)), ("linear cost", n))
    return best


def row(n):
    # Direct multiplicative recursion, including the alternating signs.
    values = [(-1)**n]
    for i in range(1, n+1):
        values.append(-values[-1]*(n+1-i)//i)
    check(values[-1] == 1, "last coefficient")
    return values


def collisions(tally):
    for h in range(2, 6):
        for k in sieve(8*h+3):
            if k <= h:
                continue
            for p in sieve(89):
                if p <= h or k == p:
                    continue
                plan = Plan(k, p, h)
                if plan.certified:
                    continue
                pair = plan.collision()
                check(pair[-1][0] == k*p and all(1 <= abs(v) <= h and i>0 for i,v in pair)
                      and len(dict(pair)) == len(pair), "invalid input")
                # On the two inputs only the assigned orders differ. Check
                # the difference in the terminal reading before score scaling.
                diff = sum((-1)**(k*p-i)*comb(k*p, i)*v for i, v in pair)
                check(diff%p == 0, "collision does not reproduce")
                tally["collisions"] += 1


def complete(plan, tally):
    """For the given order, exhaust all possible surviving one-hot signals."""
    n, p, h = plan.n, plan.p, plan.H
    co = row(n)
    nz = [(j, v%p) for j, v in enumerate(co) if j and v%p]
    check([j for j, v in nz] == list(range(p, n+1, p)), "decimation")
    alphabet = [(v, 0) for v in range(-h, h+1) if v]+[(0, v) for v in range(-h, h+1) if v]
    seen = {}
    clash = False
    least = p
    reads = []
    def read(i):
        reads.append(i)
        return ((1, 0) if i == 0 else last) if i in (0, n) else None
    compiled = plan.compile() if plan.certified else None
    for values in product(alphabet, repeat=len(nz)):
        # Only the first contribution is fixed. It cancels exactly.
        a, b = co[0]%p, 0
        for (x, y), (_, c) in zip(values, nz):
            a += x*c
            b += y*c
        last = (a%p, b%p)
        truth = int(values[-1][0] == 0)
        clash |= seen.setdefault(last, truth) != truth
        if plan.certified:
            reads.clear()
            check(plan.select(read) == truth and reads == [0, n], "misclassification")
            reads.clear()
            check(compiled(read) == truth and reads == [0, n], "compiled selector")
            scores = plan.scores((1, 0), last)
            least = min(least, scores[truth]-scores[1-truth])
    check(clash != plan.certified, "failed necessity or sufficiency")
    if not clash:
        check(least >= plan.gap-plan.budget, "gap")
    tally["assignments"] += len(alphabet)**len(nz)
    return least if not clash else "ambiguous"


def main():
    c = Counter()
    for k, p, h in [(3, q, 2) for q in (5, 7, 11, 13, 17, 19, 23)]+[(5, 61, 2),(5, 67, 2),
                                                                 (5, 127, 2),(5, 97, 3)]:
        plan = Plan(k, p, h)
        print(k, p, h, "observed gap", complete(plan,c), flush=True)
    collisions(c)
    for n in (15, 39, 51, 335, 635, 959, 1883, 3563, 90101):
        print("linear", n, all_costs(n), flush=True)
        c["linear_rows"] += 1
    print(dict(c))


if __name__ == "__main__":
    main()
