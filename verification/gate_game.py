"""Construct and check the full 110 by 110 query lower-bound matrix.

The checker deliberately inspects the entire paid reply, including the
slope, intercept, pairs and raw readings. If any one reveals an extra
bit on a different location, the proposed lower bound can fail.
"""
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.gatecodec import atom, fit, shape, possible
from algofoundry.gatesearch import REGULAR, discover


def need(test, why):
    if not test:
        raise ArithmeticError(why)


def challenge(hide, change):
    """The baseline is 1,2,...,64. One unsampled entry moves by one."""
    return tuple(t+1+change*(t == hide) for t in range(64))


def inspect(sample=REGULAR):
    missing = [i for i in range(64) if i not in sample]
    n = len(missing)
    keys = list(product(missing, (-1, 1)))
    menu = [(0, atom(17, -s*j)) for j, s in keys]
    need(0 in sample and 63 in sample and n and len(set(menu)) == 2*n, "sample")
    curves = [shape(a) for a in menu]
    base = {i: i+1 for i in sample}
    answers = []
    for r, (k, move) in enumerate(keys):
        y = challenge(k, move)
        need(tuple(sorted(y)) == y and all(y[i] == v for i, v in base.items()), "pilot")
        row = []
        for j, (t, guess) in enumerate(keys):
            h = curves[j]
            result = fit(y, h)
            z = [64*word-64*i-h[i] for i, word in enumerate(y)]
            low, high = min(z), max(z)
            need(z[0] == z[-1] == 0 and z[t] in (low, high), "anchors")
            need(high-low == (65 if j == r else 193 if k == t else 129), "range")
            need(result.slope == 64 and result.phase == (low+63) % (1 << 22), "line")
            need(result.width == (1 if j == r else 2), "one winner")
            need(result.pairs == ((0, t), (t, 63)), "revealed coordinates")
            need(not possible(y, h, result.pairs, result.width-1), "inadequate certificate")
            row.append((result, (y[0], y[t], y[-1])))
        answers.append(row)
    for j, (t, guess) in enumerate(keys):
        wrong = {answers[i][j] for i, (k, _) in enumerate(keys) if k != t}
        need(len(wrong) == (1 if n > 1 else 0), "location leaked")
    # Ask the real planner. Reuse the independently checked entire replies.
    lengths = []
    for r in range(len(keys)):
        def submit(j):
            a, values = answers[r][j]
            return a, dict(zip((0, keys[j][0], 63), values, strict=True))
        winner, calls, _ = discover(menu, base, submit)
        need(winner[0] == r and len(calls) <= n+1, "missed winner")
        lengths.append(len(calls))
    need(max(lengths) == n+1, "no sharp path")
    return n, len(answers)**2, min(lengths), max(lengths)


def tails():
    """Count successes of every ordered, signed first pass at small sizes."""
    for m in range(1, 6):
        options = tuple(range(m))
        for order in permutations(options):
            for sign in product((-1, 1), repeat=m):
                lengths = [1+order.index(j)+int(s != sign[j])
                           for j, s in product(options, (-1, 1))]
                need(sum(lengths) == m*(m+2), "mean")
                need(all(sum(u <= t for u in lengths) == 2*t-1
                         for t in range(1, m+1)), "tail")
    m = 64-len(REGULAR)
    return Fraction(m+2, 2)


if __name__ == "__main__":
    print("hidden positions, transcripts, smallest and largest search", inspect())
    print("minimax mean on the signed-location family", tails())
