"""Independently replay the held-out four-arm programs with the standard library."""
from collections import Counter, deque
from pathlib import Path
import json
import runpy
import sys

basis = runpy.run_path(str(Path(__file__).resolve().with_name("basis.py")))
require = basis["require"]


def skeleton(graph, k):
    """Trace the eight paths through degree-two vertices and check the topology."""
    special = {i for i, a in enumerate(graph) if len(a) != 2}
    require(len(special) == 5 and len(graph) == 5+16*k, "wrong order")
    centers = [v for v in special if len(graph[v]) == 4]
    require(len(centers) == 1, "no unique center")
    center, = centers
    edges = Counter()
    used = set()
    for v in special:
        for u in graph[v]:
            edge = tuple(sorted((v, u)))
            if edge in used:
                continue
            a = v
            n = 0
            while True:
                edge = tuple(sorted((a, u)))
                require(edge not in used, "edge overlap")
                used.add(edge)
                n += 1
                if u in special:
                    break
                a, u = u, next(iter(graph[u]-{a}))
            require(n == 2*k+1, "bad subdivision")
            edges[tuple(sorted((v, u)))] += 1
    expected = Counter(tuple(sorted((v, i))) for v in special-{center} for i in [center, v])
    require(edges == expected and len(used)*2 == sum(map(len, graph)), "wrong arm graph")


def trace(name, graph, order, reverse=False):
    """Use the closed forms of the three recorded expressions."""
    alive = set(range(len(graph)))
    for want in order:
        adj = {v: graph[v] & alive for v in alive}
        degree = {v: len(a) for v, a in adj.items()}
        def priority(v):
            d = degree[v]
            s = sum(degree[u] for u in adj[v])
            if name == "base":
                return -2*d+s*(1+int(d == 1))
            if d != 2:
                return -d
            depth = 8 if name == "one" else len(graph)
            group = {v}
            work = deque([(v, 0)])
            while work:
                x, t = work.popleft()
                if t == depth:
                    continue
                for u in adj[x]-group:
                    if degree[u] == 2:
                        group.add(u)
                        work.append((u, t+1))
            outside = set().union(*(adj[j] for j in group)) - group
            return -d + (s if len(outside) == 1 else 0)
        require(alive and max(sorted(alive, reverse=reverse), key=priority) == want, "schedule disagrees")
        alive.difference_update(adj[want] | {want})
    require(not alive, "short trace")


def check_case(case, k, control=None):
    require(case["k"] == k, "test ID")
    q = case["problem"]
    rows = [set() for _ in range(q["m"])]
    for i, j, x, y, z in q["edges"]:
        require(0 <= i < len(rows) and 0 <= j < q["n"] and x == y == z == 0 and
                j not in rows[i], "coefficient out of domain")
        rows[i].add(j)
    squares, raw = basis["conflict"]([sorted(row) for row in rows])
    columns = [sorted({j for i, j in sq}) for sq in squares]
    require(len(set(map(tuple, columns))) == len(squares), "duplicate column pair")
    index = sorted(range(len(squares)), key=columns.__getitem__)
    remap = {v: i for i, v in enumerate(index)}
    graph = [{remap[j] for j in raw[v]} for v in index]
    skeleton(graph, k)
    direct = len(q["edges"])-len(rows)
    require(case["optimum"] == direct-8*k-1, "analytical optimum")
    require(set(case["solutions"]) == {"base", "one", "full"}, "missing ablation")
    if control:
        require(control["k"] == k and control["optimum"] == case["optimum"], "wrong reversal case")
        require(set(control["reverse"]) == set(case["solutions"]), "missing reversal")
        for name, item in control["reverse"].items():
            trace(name, graph, item["selected"], reverse=True)
            require(item["ops"] == direct-len(item["selected"]) == case["optimum"]+int(name=="base"),
                    "reverse tie result")
    for name, outcome in case["solutions"].items():
        p, choices = outcome["program"], outcome["selections"]
        require(p["inputs"] == q["n"] and p["task"] == q["name"], "wrong problem")
        trace(name, graph, choices)
        require(len(p["ops"]) == direct-len(choices) == case["optimum"]+int(name != "full"),
                "incorrect operation count")
        values = [1 << j for j in range(q["n"])]
        for t, (a, b, x, y, z) in enumerate(p["ops"]):
            require(0 <= a < len(values) and 0 <= b < len(values) and x == y == z == 0,
                    "bad instruction")
            require(values[a] & values[b] == 0, "doubled coefficient")
            values.append(values[a] | values[b])
            if t < len(choices):
                require([a, b] == columns[index[choices[t]]], "instruction disagrees with action")
        require(len(p["out"]) == len(rows), "wrong output count")
        for (u, x, y, z), target in zip(p["out"], rows):
            require(x == y == z == 0 and 0 <= u < len(values) and
                    values[u] == sum(1 << j for j in target), "output disagrees")


def audit(training, test, controls=None):
    data = json.loads((test/"four.json").read_bytes())
    checkpoints = json.loads((training/"active.json").read_bytes())
    first = json.loads((training/"source.json").read_bytes())["initial_ids"][0]
    require(first == 1338, "changed seed head")
    for t, cap in enumerate([8, "until_stable"]):
        model = checkpoints[t]["selected"]
        require(model["coefficients"] == [-1, 0, 0, 1] and model["program"] ==
                {"degree": 2, "left": "one", "right": "outside", "relation": "=", "rounds": cap},
                "wrong selected program")
    require(len(data) == 7, "incomplete test panel")
    checks = json.loads(controls.read_bytes())["sensitivity"] if controls else [None]*len(data)
    require(len(checks)==len(data), "reversal count")
    for k, case in enumerate(data, 10):
        check_case(case, k, checks[k-10])
    if controls:
        print("all 21 reverse-order traces verified")
    print("21 four-arm programs, full decisions, analytical optima and all output sets verified")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:] or ["results/growth", "results/grow_test"]))
