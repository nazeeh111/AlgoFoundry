"""Small independent oracles. Nothing from native pair enumeration is imported."""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations

from .matrix import Matrix


def components(t):
    # Quadratic in the number of pair occurrences, intended for audit.
    matches = defaultdict(list)
    for i, j in combinations(range(len(t.edges)), 2):
        a, b = t.edges[i], t.edges[j]
        if a[0] != b[0]:
            continue
        if a > b:
            a, b = b, a
        key = (a[1], b[1], *(v-u for u, v in zip(a[2:], b[2:])))
        matches[key].append(frozenset([i, j]))
    sets = [{i} for i in range(len(t.edges))]
    for group in matches.values():
        for x, y in combinations(group, 2):
            if x.isdisjoint(y):
                joined = set.union(*(sets[i] for i in x | y))
                for i in joined:
                    sets[i] = joined
    return sorted(set(tuple(sorted(s)) for s in sets))


def lower_bound(t):
    return t.direct - sum(len(s) - 1 - (len(s)-1).bit_length() for s in components(t))


def induced(t, indices):
    """Extract a component with contiguous input and output labels."""
    e = sorted(t.edges[i] for i in indices)
    rows = sorted({r for r, *_ in e})
    cols = sorted({c for _, c, *_ in e})
    return Matrix(t.name+"-part", len(cols), len(rows),
                  tuple((rows.index(r), cols.index(c), *v) for r, c, *v in e))


def normalize(S):
    first = min(S)
    return tuple(sorted((v, a-first[1], b-first[2], c-first[3]) for v, a, b, c in S))


def optimum(t, limit=12):
    """Minimize *all* binary subexpression DAGs, without pair candidates.

    Process a largest needed sum. Its two children are strictly smaller.
    Equal tagged supports up to translation can always share a definition.
    Every binary partition of the chosen support is explored. No maximal
    matching, component or learned bound is used to prune the recursion.
    """
    if len(t.edges) > limit:
        raise ValueError("exact oracle size limit")
    roots = [set() for _ in range(t.m)]
    for r, *e in t.edges:
        roots[r].add(tuple(e))

    @lru_cache(maxsize=None)
    def visit(need):
        if not need:
            return 0
        target = max(need, key=lambda s: (len(s), s))
        rest = need - {target}
        best = sum(len(s)-1 for s in need)
        for bits in range(1, 1 << (len(target)-1)):
            left = [target[-1]]
            right = []
            for i, item in enumerate(target[:-1]):
                (right if bits >> i & 1 else left).append(item)
            sub = rest | {normalize(v) for v in [left, right] if len(v) > 1}
            if 1 + len(sub) < best:
                best = min(best, 1+visit(sub))
        return best
    return visit(frozenset(normalize(v) for v in roots if len(v) > 1))


def component_optimum(t, limit=12):
    saving = 0
    for indices in components(t):
        if len(indices) < 2:
            continue
        sub = induced(t, indices)
        saving += sub.direct - optimum(sub, limit=limit)
    return t.direct - saving
