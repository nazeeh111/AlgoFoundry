"""Audit how the size of a teaching suite depends on the lookahead cap.

No learner imports or third-party packages. Run from the repository root as
python3 -I verification/horizon.py. See docs/horizon.md for the all-real proof.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import json
import runpy
import sys

here = Path(__file__).resolve().parent
pair = runpy.run_path(str(here / "pair.py"))
basis = runpy.run_path(str(here / "basis.py"))
check = pair["check"]
positions = list(combinations(range(4), 2))


def cycle_members(g):
    covered, marked = set(), set()
    for i in range(len(g)):
        pending = [(i,)]
        while pending:
            seq = pending.pop()
            for j in g[seq[-1]]:
                if j > i and j not in seq:
                    pending.append(seq+(j,))
                elif j == i and len(seq) > 2 and seq[1] < seq[-1]:
                    for u, v in zip(seq, seq[1:]+(i,)):
                        edge = tuple(sorted([u, v]))
                        check(edge not in covered, "edge in multiple cycles")
                        covered.add(edge)
                    if sum(len(g[v]) > 2 for v in seq) == 1:
                        marked.update(v for v in seq if len(g[v]) == 2)
    return marked


def measurements(g, r):
    """Compute each boundary by synchronous expansion and edge counting."""
    part = [{i} for i in range(len(g))]
    for _ in range(len(g) if r is None else r):
        old = part
        part = [p.union(j for i in p for j in g[i] if len(g[i]) == len(g[j])) for p in old]
        if old == part:
            break
    entries = []
    for v, members in enumerate(part):
        neighbors = Counter(j for i in members for j in g[i] if j not in members)
        entries.append((1, len(g[v]), sum(neighbors.values()), len(neighbors)))
    return entries


def trigger(row, probe):
    g, i, j, op = probe
    if g != row[1]:
        return 0
    return int((row[i] < row[j], row[i] == row[j], row[i] > row[j])[op])


def certified(probe, rounds):
    if probe[0] != 2 or rounds is not None:
        return None
    return tuple(trigger(row, probe) for row in [(1, 2, 2, 2), (1, 2, 2, 1)])


@lru_cache(maxsize=None)
def safe_weights(flags):
    """191 inequalities for the induced marked signature table."""
    if flags is None:
        return frozenset()
    def description(code):
        ds = tuple(map(int, code.rstrip("*")))
        bit = flags[code.endswith("*")] if len(ds) == 2 else 0
        return len(ds), sum(ds), bit
    inequalities = set((description(a), description(b)) for a, b in basis["comparisons"]())
    def score(key):
        d, s, bit = key
        return d*(a+bit*c)+s*(b+bit*e)
    result = set()
    for a, b, c, e in product(range(-2, 3), repeat=4):
        if all(score(i) > score(j) for i, j in inequalities):
            result.add((a, b, c, e))
    return frozenset(result)


@lru_cache(maxsize=None)
def passing(rows):
    good = set()
    for a, b, c, e in product(range(-2, 3), repeat=4):
        # A forbidden representative wins every tie in this test.
        _, forbidden = max((d*(a+c*t)+s*(b+e*t), unsafe) for d, s, t, unsafe in rows)
        if not forbidden:
            good.add((a, b, c, e))
    return frozenset(good)


def audit(record, verbose=True):
    R = record["radius"]
    check(type(R) is int and R >= 0, "bad cap")
    L = 4*((R+6)//4)
    graphs = []
    for name, n, alpha in [
        ("F", 31, 18), ("H", 33+4*L, 17+2*L), ("H0", 49, 25), ("K", 9+2*L, 5+L)
    ]:
        item = record[name]
        taps = item if name == "F" else item["taps"]
        check(len(set(taps)) == len(taps), "duplicate taps")
        g = pair["graph"](taps)
        M, forced = pair["forced_values"](g)
        check(len(g) == n and M == alpha, "order or optimum")
        marked = cycle_members(g)
        uns = [a < M for a in forced]
        features = [(len(s), sum(len(g[j]) for j in s)) for s in g]
        counts = defaultdict(list)
        for i, (d, s) in enumerate(features):
            counts[d, s, int(i in marked)].append(uns[i])
        if name != "F":
            check(item["radius"] == (0 if name == "H0" else R), "wrong cap")
            table = [[*k, len(v), sum(v)] for k,v in sorted(counts.items())]
            check(item["values"] == dict(n=n, best=M, features=table), "wrong signatures")
            pair["expand"](item["program"], taps, M)
        graphs.append((g, features, uns))
        if verbose:
            print(name, "choices", n, "optimum savings", M, "taps", len(taps))
    survivors = 0
    probes = 0
    for r in [*range(R+1), None]:
        views = [measurements(g, r) for g, _, _ in graphs]
        routines = [(d, i, j, q) for d in range(1, 5) for i, j in positions for q in range(3)]
        if r == 0:
            routines.append((0, 0, 1, 0))
        for p in routines:
            answers = []
            for (_, features, unsafe), values in zip(graphs, views):
                rows = frozenset((d, s, trigger(row, p), bad)
                                 for (d,s), bad, row in zip(features, unsafe, values))
                answers.append(passing(rows))
            F, H, H0, K = answers
            right = safe_weights(certified(p, r))
            check(F & H == F & H0 & K == F & K == right, "regression outside the equivalence")
            probes += 1
            survivors += len(right)
    check(probes == 1+72*(R+2), "routine count")
    if verbose:
        print(probes*625, "settings including every integer radius through", R,
              "and closure,", survivors, "universally exact")
    return survivors


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/grow_test/horizon.json")
    audit(json.loads(path.read_bytes()))
