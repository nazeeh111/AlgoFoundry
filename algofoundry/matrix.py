"""Sparse multi-channel reductions. Includes an implementation-independent verifier."""
from __future__ import annotations
import json
import re
import subprocess
from dataclasses import dataclass
from functools import lru_cache

from .core import ROOT, Task

SOLVER = ROOT / "build/discover"


@dataclass(frozen=True)
class Matrix:
    name: str
    n: int
    m: int
    # Output, input, dx, dy, dz.
    edges: tuple[tuple[int, int, int, int, int], ...]

    def __post_init__(self):
        if not re.fullmatch("[A-Za-z0-9_.-]+", self.name):
            raise ValueError("bad name")
        if not (0 < self.m <= len(self.edges) and 0 < self.n <= len(self.edges)):
            raise ValueError("bad shape")
        if len(set(self.edges)) != len(self.edges):
            raise ValueError("duplicate term")
        if any(len(e) != 5 or any(type(x) is not int for x in e)
               for e in self.edges):
            raise ValueError("bad edge")
        if {e[0] for e in self.edges} != set(range(self.m)):
            raise ValueError("invalid or missing output")
        if {e[1] for e in self.edges} != set(range(self.n)):
            raise ValueError("invalid or missing input")

    @classmethod
    def masks(cls, t: Task):
        return cls(t.name, 1, len(t.masks), tuple((r, 0, *p)
                   for r, mask in enumerate(t.masks) for p in mask))

    @classmethod
    def sets(cls, name, rows):
        rows = [list(row) for row in rows]
        names = sorted(set().union(*rows))
        lookup = dict(zip(names, range(len(names))))
        return cls(name, len(names), len(rows),
                   tuple(sorted((r, lookup[c], 0, 0, 0)
                                for r, row in enumerate(rows) for c in row)))

    def transpose(self):
        return Matrix(self.name + "-t", self.m, self.n,
                      tuple(sorted((c, r, *p) for r, c, *p in self.edges)))

    @property
    def direct(self):
        return len(self.edges) - self.m

    def encode(self):
        return " ".join(map(str, (self.name, self.n, self.m, len(self.edges),
                         *(x for e in self.edges for x in e)))) + "\n"

    def canonical(self):
        """Ignore output permutation, independent output shifts and edge order."""
        groups = [[] for _ in range(self.m)]
        for i, j, x, y, z in self.edges:
            groups[i].append((j, x, y, z))
        rows = []
        for row in groups:
            row.sort()
            _, u, v, w = row[0]
            rows.append(tuple((j, x-u, y-v, z-w) for j, x, y, z in row))
        return self.n, tuple(sorted(rows))


def validate(t, p):
    """Expand each instruction to individual tagged input samples, with multiplicity."""
    if p["task"] != t.name or p["inputs"] != t.n or len(p["out"]) != t.m:
        raise ValueError("wrong problem")
    if len(p["ops"]) > t.direct:
        raise ValueError("over budget")
    polys = [[(i, 0, 0, 0)] for i in range(t.n)]
    depth = [0] * t.n
    for op in p["ops"]:
        if len(op) != 5 or any(type(x) is not int for x in op):
            raise ValueError("bad instruction")
        a, b, dx, dy, dz = op
        if not (0 <= a < len(polys) and 0 <= b < len(polys)):
            raise ValueError("invalid operands")
        terms = polys[a] + [(c, x+dx, y+dy, z+dz) for c, x, y, z in polys[b]]
        if len(terms) > len(t.edges) or len(terms) != len(set(terms)):
            raise ValueError("multiplicity")
        polys.append(terms)
        depth.append(1 + max(depth[a], depth[b]))
    actual = []
    for r, out in enumerate(p["out"]):
        if len(out) != 4 or any(type(x) is not int for x in out):
            raise ValueError("bad root")
        i, dx, dy, dz = out
        if not 0 <= i < len(polys):
            raise ValueError("out-of-range root")
        actual.extend((r, c, x+dx, y+dy, z+dz) for c, x, y, z in polys[i])
    if sorted(actual) != sorted(t.edges):
        raise ValueError(f"coefficient mismatch in {t.name}")
    if "trace" in p and t.direct - sum(m[6]-1 for m in p["trace"]) != len(p["ops"]):
        raise ValueError("ledger disagrees with program")
    return max(depth)


def execute(p, field, site=(0, 0, 0), f=lambda x, y: x + y):
    """Reference scalar interpreter for any associative, commutative binary operator."""
    @lru_cache(None)
    def val(i, x, y, z):
        if i < p["inputs"]:
            return field(i, x, y, z)
        a, b, u, v, w = p["ops"][i-p["inputs"]]
        return f(val(a, x, y, z), val(b, x+u, y+v, z+w))
    x, y, z = site
    return [val(i, x+u, y+v, z+w) for i, u, v, w in p["out"]]


def native(tasks, policy="greedy", **kwargs):
    args = [str(SOLVER), "--policy", policy]
    for key, value in kwargs.items():
        if value is None or value is False:
            continue
        args.append("--" + key)
        if value is not True:
            args.append(str(value))
    tasks = list(tasks)
    for t in tasks:
        if len(t.edges) > 2048 or any(abs(v)>100000 for e in t.edges for v in e[2:]):
            raise ValueError("outside native synthesis limits (2048 entries, shifts up to 100000)")
    data = "".join(t.encode() for t in tasks)
    result = subprocess.run(args, input=data, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"{args} exited {result.returncode}: {result.stderr[-800:]}")
    return result


def synthesize(tasks, policy="greedy", **kwargs):
    tasks = list(tasks)
    result = native(tasks, policy, **kwargs)
    programs = list(map(json.loads, result.stdout.splitlines()))
    for problem, solution in zip(tasks, programs, strict=True):
        solution["depth"] = validate(problem, solution)
    return programs
