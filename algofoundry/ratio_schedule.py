"""How large can the temporary leakage be while restoring ratios one by one?

The prefix guarantee is exact over all admissible input rows with initial
leakage below one. The optimal-order calculation operates on one known
positive row at a time and is exponential. It is intended for small audits.
"""
from fractions import Fraction
from math import comb

from algofoundry.ratio_budget import check, indicator, influence, positive
from algofoundry.ratio_edits import restore


def prefix_peak(n):
    """Return (first worst prefix length, sharp peak / initial leakage).

    The value for n=1 is attained before the edit. A single recurrence
    computes the full bound in O(n) integer operations.
    """
    check(positive(n), "positive integer order required")
    best = previous = count = 0
    for i, weight in enumerate(influence(n)[:-1]):
        previous = weight-previous
        if previous > best:
            count, best = i+1, previous
    return count, 1+Fraction(best, n)


def order_peak(row, order):
    """Normalized leakage along a complete schedule, including its initial state."""
    order = tuple(order)
    n = len(row)-1
    check(all(type(i) is int for i in order) and sorted(order) == list(range(n)),
          "one index per position required")
    return tuple(indicator(restore(row, order[:i]), H=1) for i in range(n+1))


def optimal(row):
    """Exact smallest peak on a single row. Requires 2^n states.

    For each subset the last edit must come from a smaller subset.
    The smallest possible peak is attained by choosing a predecessor
    with smallest optimal peak and appending that last edit.
    """
    n = len(row)-1
    check(1 <= n <= 16, "exhaustive order search supports 1 to 16 ratios")
    scores, previous = [indicator(row, H=1)], [-1]
    for mask in range(1, 1 << n):
        chosen = [i for i in range(n) if mask >> i & 1]
        floor, j = min((scores[mask ^ (1 << i)], i) for i in chosen)
        scores.append(max(floor, indicator(restore(row, chosen), H=1)))
        previous.append(j)
    mask = (1 << n)-1
    reverse = []
    while mask:
        k = previous[mask]
        mask ^= 1 << k
        reverse.append(k)
    return scores[-1], tuple(reversed(reverse))


def smooth(n, delta):
    """Row with the order-(n-1) error coefficient -delta, up to scale."""
    check(positive(n) and type(delta) in (int, Fraction) and 0 <= delta < 1,
          "positive order and rational leakage in [0,1) required")
    return tuple(delta.denominator*comb(n, j)-delta.numerator*comb(n-1, j)
                 for j in range(n+1))


if __name__ == "__main__":
    from argparse import ArgumentParser
    from json import dumps
    p = ArgumentParser(description=__doc__)
    p.add_argument("n", type=int)
    p.add_argument("delta", type=Fraction)
    p.add_argument("--optimize", action="store_true")
    a = p.parse_args()
    w = smooth(a.n, a.delta)
    length, ratio = prefix_peak(a.n)
    summary = dict(initial=str(a.delta), prefix_peak=str(ratio*a.delta), peak_after=length)
    if a.optimize:
        cost, schedule = optimal(w)
        check(cost == max(order_peak(w, schedule)), "inconsistent order")
        summary.update(best_peak=str(cost), best_order=schedule)
    print(dumps(summary, indent=2))
