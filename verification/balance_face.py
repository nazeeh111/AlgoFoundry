"""Certify exactly which real priors nearest to uniform attain seven calls.

No sampling or linear programming package. The product of simplices has
42 vertices. The risk of a candidate is a maximum of affine functions.
A comparison between two *terms* can be certified on just the vertices.
We never interpolate a maximum from its vertex values.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.quiet_balance import (
    IDX, NAMES, best, boundary, children, earliest, members, universe,
)
from verification.quiet_game import UNIVERSE, accepts, check, concrete, solutions

BOOKS = Path("results/routed/balance-face.json")
PREFIX = (401, 316, 388, 247)
FOUR = (10, 28, 32, 53)


def submask(indices):
    return sum(1 << j for j in indices)


@lru_cache(None)
def face():
    gain, loss = boundary()
    return submask(gain), submask(loss)


def least_difference(y, x):
    """Minimum of mass(y) - mass(x) in votes over all 42 vertex priors."""
    gain, loss = face()
    n, u = y
    m, v = x
    # A gain must add one if all gain indices lie in y minus x. It can
    # subtract one if any lies in x minus y. A loss is the reverse.
    return (2*(n-m) + int(u & ~v & gain == gain) - int(bool(v & ~u & gain))
            + int(v & ~u & loss == loss) - int(bool(u & ~v & loss)))


def dominates(first, second):
    """Every risk term of first is <= a term of second, strictly if needed."""
    i, left = first
    j, right = second
    return i != j and all(any(least_difference(y, x) >= int(i > j) for y in right)
                          for x in left)


@lru_cache(None)
def choices(state):
    """Superset of the possible greedy choices with their exact risk terms."""
    gain, loss = face()
    cap, opt = best(state, 1, ())
    if not cap:
        return {earliest(opt): ()}
    # A child with r envelopes has mass in [2r-1,2r+1]. Only actions
    # of cardinality risk cap and cap+1 can remain. Smaller children
    # never raise the maximum for a particular action.
    allowed = UNIVERSE
    terms = {}
    for child, n, passes in children(state):
        if n > cap+1:
            allowed &= passes
        elif n >= cap:
            term = (n, child & (gain | loss))
            terms[term] = terms.get(term, UNIVERSE) & passes

    unique = {}
    for j in members(allowed):
        fails = [x for x, passes in terms.items() if not (passes >> j) & 1]
        high = max(n for n, _ in fails)
        relevant = [v for n, v in fails if n == high]
        # Drop equal-size terms with fewer gains and more losses.
        active = tuple(sorted((high, v) for v in relevant if not any(
            u != v and not v & ~u & gain and not u & ~v & loss for u in relevant)))
        check(active, "empty risk expression")
        unique[active] = min(unique.get(active, 14896), NAMES[j])
    items = [(j, row) for row, j in unique.items()]
    out = dict(y for y in items if not any(dominates(x, y) for x in items))
    check(out, "every option discarded")
    return out


def force_on_face():
    """All boundary priors in the candidate product choose 8444 after 280."""
    state = universe()[2][280]
    gain, loss = face()
    for j in members(gain):
        for k in members(loss):
            score, moves = best(state, 2, ((1 << j, 1), (1 << k, -1)))
            check(score == 25 and earliest(moves) == 8444, "wrong forced move")
    # Comparing the two individual vertex values would not in general
    # suffice. Here the two active terms are constant across the product.
    # The lower bound 25 for any other action follows from risk >=13.
    menu = universe()[0]
    for j, required, d, level in [(11312, gain, 579, 12), (8444, loss, 316, 13)]:
        mask = state & universe()[2][d]
        check((mask & (gain | loss)) == required and mask.bit_count() == level,
              "varying risk at forced tie")
        check(j in menu, "unknown menu entry")


def height(fixed):
    """May even switch priors between states, respecting the forced moves."""
    _, root, supports = universe()
    at_nine = supports[401] & supports[316]

    @lru_cache(None)
    def depth(state):
        legal = choices(state)
        if state == supports[280]:
            legal = [8444]
        if fixed is not None and state == at_nine:
            legal = [fixed]
        longest = 1
        for j in legal:
            for child, _, yes in children(state):
                if not (yes >> IDX[j]) & 1:
                    check(child < state, "a choice stalls")
                    longest = max(longest, 1 + depth(child))
        return longest

    results = [depth(root), depth.cache_info().currsize]
    depth.cache_clear()
    return results


def obstruction(books):
    """Any ordering of the four final representatives can be forced to the last."""
    menu, state, masks = universe()
    required = ((14512,), (8548, 14513), (11316,), (5249,))
    for d, expected in zip(PREFIX, required, strict=True):
        if d == 388:
            # At this state choose 11316 exactly if both inequalities in
            # the failure region are strict. See docs/quiet-balance.md.
            pair = choices(state)
            terms = {j: {(n, tuple(sorted(members(v)))) for n, v in row} for j, row in pair.items()}
            check(terms == {8432: {(5, (20, 32)), (5, (28, 32, 53))},
                            11316: {(5, (10, 20, 53)), (5, (28, 32, 53))}},
                  "nine-envelope decision")
        else:
            check(set(choices(state)) == set(expected), "unaccounted move")
        check(all(not (accepts(d) >> IDX[j]) & 1 for j in expected), "prefix unavailable")
        state &= masks[d]
    check(state == submask(FOUR), "wrong last four")
    subset = state
    while subset:
        check(set(choices(subset)) <= {menu[i] for i in members(subset)},
              "possible external action")
        subset = (subset-1) & state
    check([row["winner"] for row in books] == list(FOUR), "witness roster")
    for row in books:
        target = row["winner"]
        ds = concrete(row["groups"])
        check(set(PREFIX) <= ds and (solutions(ds) >> IDX[menu[target]]) & 1,
              "invalid four-event completion")
        others = sorted(set(FOUR)-{target})
        for i, d in zip(others, row["replies"], strict=True):
            check(d in ds and not (accepts(d) >> IDX[menu[i]]) & 1
                  and masks[d] & state == state ^ (1 << i), "not an isolated rejection")


def verify(books):
    force_on_face()
    obstruction(books)
    success, general = height(8432), height(None)
    check(success[0] == 7 and general[0] == 8, "unexpected depth")
    print("Continuous boundary, certified depth and states", success, general)
    print("Four actual instruments force the eighth call on the strict failure region.")


if __name__ == "__main__":
    verify(json.loads(BOOKS.read_bytes()))
