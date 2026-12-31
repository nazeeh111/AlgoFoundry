"""Proof by independent replay and consistency of hidden orders.

No imports from the deployed policies, compiler, training, or online search.
A reference transcript and a guarded transcript on a common feasible
instance must share an envelope, pass each other's solutions and induce
an acyclic order on their distinct replies. We allow *all* pairs satisfying
these necessary conditions, even ones with no physical joint realization.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.quiet_balance import (
    DIGEST, PROOF, IDX, audit_proof, best, earliest, members, universe,
)
from verification.quiet_game import (
    accepts, check, concrete, load, read, solutions,
)

EXPECTED = "d539759f6219b3e28f5436fbb951835d1a09dfdebdf973ffe0447ee3a8e7daf6"
MODEL = Path("model/quiet-guard.json")
REPORT = Path("results/routed/guard.json")


def passes(j, d):
    return accepts(d) >> IDX[j] & 1


def ordered(trace):
    """Peel a reply that could be first. Every forced precedence must hold."""
    replies = {r for _, r in trace}
    while replies:
        front = {r for r in replies
                 if all(d == r or d not in replies or passes(j, r) for j, d in trace)}
        if not front:
            return False
        replies -= front
    return True


@lru_cache(None)
def move(s, loss):
    weight = () if not loss else ((1 << 16, 1), (1 << loss, -1))
    return earliest(best(s, 2, weight)[1])


@lru_cache(None)
def next_states(s, j):
    return tuple((r, s & mask) for r, mask in universe()[2].items()
                 if s & mask and not passes(j, r))


def lower():
    """Two forced actions suffice for a reduction to the eight-call obstruction."""
    lower = read()[1]
    books = lower["books"] + lower["extra"]
    for i, j in ((1, 14512), (13, 11312)):
        ds = concrete(books[i])
        check(solutions(ds) == 1 << IDX[j], "alternative solution")
        if i == 13:
            check(280 in ds and not passes(14512, 280), "first reply")
    check(not passes(11312, 579), "second reply")
    paths = audit_proof(load(PROOF, DIGEST))
    check(len(paths) == 212, "invalid obstruction")
    # Two physical books give the same six rejections under naive insertion.
    trace = ((14512, 280), (8444, 576), (11312, 576), (11313, 256), (5174, 294), (5192, 318))
    leading = (280, 576, 256, 294, 318)
    for i, j in ((65, 11345), (96, 8449)):
        ds = concrete(books[i])
        check(solutions(ds) == 1 << IDX[j] and set(leading) <= ds, "indistinguishable pair")
        for k, r in trace:
            check(next(d for d in leading if not passes(k, d)) == r, "inconsistent priority")
    return len(paths)


def proof(loss, edits):
    menu, root, masks = universe()
    a, z = masks[280], masks[280] & masks[576]

    @lru_cache(None)
    def height(s):
        return 1 + max((height(t) for _, t in next_states(s, move(s, loss))), default=0)

    check(move(root, loss) == 14512 and move(a, loss) == 11312 and move(a, 26) == 8444,
          "wrong recommendation")
    check([(r, height(s)) for r, s in next_states(root, 14512) if height(s) > 6] == [(280, 7)],
          "unguarded branch")
    check(not passes(8444, 576) and z.bit_count() == 8, "alternate branch")

    # If the inserted move succeeds, any possible reference rejection must
    # pass that move, and the reference must next solve in at most one call.
    for r, t in next_states(a, 11312):
        if passes(8444, r):
            check(move(t, loss) == 8444, "uncounted saving")

    # Run the reference tree, reusing the first rejection of 8444. Take
    # every possible supported reply, including infeasible priority orders.
    # The real set always equals shadow intersected with the stored reply.
    stop = Counter()
    finals = set()

    def replay(s, saved, count, length):
        remaining = s & masks[saved]
        if not remaining:
            return
        if count == 6:
            check(length in (5, 6) and remaining.bit_count() == 1, "last move ambiguous")
            j = menu[remaining.bit_length()-1]
            check(not next_states(remaining, j), "last move can fail with support")
            stop[length] += 1
            finals.add(j)
            return
        w = move(s, loss)
        if w == 8444:
            check(length == count-1 and s & masks[saved] != s, "invalid cache hit")
            replay(remaining, saved, count, length+1)
        else:
            for _, t in next_states(s, w):
                replay(t, saved, count+1, length+1)

    for r, _ in next_states(a, 8444):
        if r != 576:
            replay(a, r, 2, 1)
    check(stop == {5: 8005, 6: 354} and len(finals) == 9, "frontier changed")

    # Enumerate complete paths admitting acceptance at any internal node.
    # Unlike synthesis, the checker does not assume the first divergence
    # has one of a fixed set of replies and does not track DP obligations.
    def paths(s, trail, guarded):
        w = move(s, loss)
        if guarded:
            w = edits.get(s, w)
        yield s, trail, w
        check(len(trail) < (7 if guarded else 8), "cap exceeded")
        for r, t in next_states(s, w):
            check(t < s, "no progress")
            yield from paths(t, (*trail, (w, r)), guarded)

    first = ((14512, 280),)
    prefix = (*first, (8444, 576))
    guard = list(paths(z, prefix, True))
    check(max(len(t) for _, t, _ in guard) == 6 and len(guard) == 542, "branch count")
    visited = {s for s, _, _ in guard}
    check(edits.keys() <= visited, "unused correction")
    refs = Counter()
    rejected = Counter()
    by_length = {}
    for n in range(1, 8):
        by_length[n] = [(s, t, w, solutions(d for _, d in t)) for s, t, w in guard
                        if n-len(t) not in range(-1, 5)]
    for s, trace, w in paths(a, first, False):
        n = len(trace)
        refs[n+1] += 1
        if not s & z or not passes(w, 576):
            continue
        possible = solutions(d for _, d in trace)
        for t, route, j, valid in by_length[n]:
            if not t & s or not valid >> IDX[w] & 1 or not possible >> IDX[j] & 1:
                continue
            check(not ordered(trace + route), ("possible violation", trace, w, route, j))
            rejected[n+1, len(route)+1] += 1
    height.cache_clear()
    return dict(frontier=sorted(stop.items()), final=sorted(finals),
                special=len(guard), states=len(visited), reference=sorted(refs.items()),
                cyclic=sorted((u, v, k) for (u, v), k in rejected.items()))


def calculate():
    raw = MODEL.read_bytes()
    check(sha256(raw).hexdigest() == EXPECTED, "unexpected policy")
    config = json.loads(raw)
    check([config[k] for k in ("trigger", "alternate", "late_gain", "late_loss")] ==
          [280, 576, 16, 39], "settings changed")
    edits = {sum(1 << i for i in ids): j for ids, j in config["repairs"]}
    check(len(edits) == 4, "repair count")
    return dict(obstruction=lower(), uniform=proof(0, edits), late=proof(39, edits))


if __name__ == "__main__":
    result = calculate()
    data = json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n"
    if sys.argv[1:] == ["--json"]:
        print(data, end="")
    else:
        check(not sys.argv[1:] and data.encode() == REPORT.read_bytes(), "changed proof")
        print("Absolute bound 7, savings in [-1, 4] on feasible common orders")
        print("Reference paths", result["uniform"]["reference"])
        print("Last moves", result["uniform"]["frontier"])
