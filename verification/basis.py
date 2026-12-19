"""Check the 191 finite witnesses using only the Python standard library.

Usage: python3 verification/basis.py [results/basis/cases.json]
No imports from the generator, graph library, learning code or compiler.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, combinations_with_replacement, product
from pathlib import Path
import json
import sys


def require(test, message):
    if not test:
        raise ValueError(message)


def comparisons():
    """Enumerate the theorem's inequalities as strings, with '*' for marked."""
    for k in "234":
        for n in (2, 3, 4):
            for s in combinations_with_replacement("1234", n):
                if n == int(k) or "1" not in s:
                    yield k, "".join(s)
    for k in "34":
        yield "2"+k+"*", "22*"
        for n in (2, 3, 4):
            for s in combinations_with_replacement("234", n):
                yield "2"+k+"*", "".join(s)


def conflict(rows):
    """All rows of the incidence matrix. Squares given by intersections."""
    sets = list(map(set, rows))
    require(all(r and sorted(set(r)) == r for r in rows), "invalid rows")
    ids = set.union(*sets)
    require(ids == set(range(len(ids))), "invalid input labels")
    squares = []
    for i, j in combinations(range(len(rows)), 2):
        for a, b in combinations(sorted(sets[i] & sets[j]), 2):
            squares.append(set(product((i, j), (a, b))))
    adj = [set() for _ in squares]
    counts = defaultdict(int)
    for square in squares:
        for e in square:
            counts[e] += 1
            require(counts[e] <= 2, "three witnesses use the same entry")
    for i, j in combinations(range(len(squares)), 2):
        overlap = squares[i] & squares[j]
        if overlap:
            require(len(overlap) == 1, "nonlinear witnesses")
            adj[i].add(j)
            adj[j].add(i)
    return squares, adj


def classify(adj):
    """Explicit path enumeration on small graphs. Each simple cycle once."""
    n = len(adj)
    require(0 < n <= 27 and all(len(v) <= 4 for v in adj), "order or degree")
    marked, covered = set(), set()
    for r in range(n):
        stack = [(r,)]
        while stack:
            path = stack.pop()
            for v in adj[path[-1]]:
                if v == r and len(path) > 2 and path[1] < path[-1]:
                    for i, j in zip(path, path[1:] + path[:1]):
                        edge = tuple(sorted((i, j)))
                        require(edge not in covered, "not a cactus")
                        covered.add(edge)
                    if sum(len(adj[q]) > 2 for q in path) == 1:
                        marked.update(q for q in path if len(adj[q]) == 2)
                if v > r and v not in path:
                    stack.append(path + (v,))
    return ["".join(sorted(str(len(adj[j])) for j in a))
            + ("*" if i in marked else "") for i, a in enumerate(adj)]


def optimum(adj, root):
    """A maximum independent set and the best one required to take root."""
    @lru_cache(maxsize=None)
    def visit(vertices):
        if not vertices:
            return 0
        q = max(vertices, key=lambda v: len(adj[v] & vertices))
        rest = vertices - {q}
        return max(visit(rest), 1 + visit(rest - adj[q]))
    vertices = frozenset(range(len(adj)))
    with_root = 1 + visit(vertices - adj[root] - {root})
    value = visit(vertices)
    visit.cache_clear()
    return value, with_root


def check(cases):
    rivals = defaultdict(set)
    missing = set(comparisons())
    for g, s in missing:
        rivals[g].add(s)
    require(len(missing) == 191, "unexpected comparison count")
    largest = defaultdict(int)
    for item in cases:
        g, s = item["guard"], item["rival"]
        require((g, s) in missing, "unrequested or duplicate pair")
        missing.remove((g, s))
        squares, graph = conflict(item["rows"])
        root = squares.index({(0, 0), (0, 1), (1, 0), (1, 1)})
        types = classify(graph)
        require(types[root] == s and g in types, "wrong root or missing guard")
        require(set(types) <= rivals[g] | {g}, "intervening signature")
        best, forced = optimum(graph, root)
        require(best > forced and [best, forced] == item["values"], "safe root")
        largest[g] = max(largest[g], len(graph))
    require(not missing, "missing cases")
    require(largest == {"2":21, "3":19, "4":21, "23*":27, "24*":23},
            "incorrect maximum sizes")
    return dict(cases=len(cases), largest=dict(largest))


if __name__ == "__main__":
    file = Path(sys.argv[1] if len(sys.argv)>1 else "results/basis/cases.json")
    print(json.dumps(check(json.loads(file.read_bytes())), sort_keys=True))
