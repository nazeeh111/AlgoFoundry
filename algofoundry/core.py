"""I/O, independent integer polynomial checker, and reference interpreter."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "build" / "forge"
Point = tuple[int, int, int]
ZERO = (0, 0, 0)


def plus(p, q):
    return tuple(a + b for a, b in zip(p, q, strict=True))


@dataclass(frozen=True)
class Task:
    name: str
    masks: tuple[tuple[Point, ...], ...]

    def __post_init__(self):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", self.name):
            raise ValueError("invalid task name")
        if not self.masks:
            raise ValueError("empty task")
        for mask in self.masks:
            if not mask or len(set(mask)) != len(mask):
                raise ValueError("empty or duplicate support")
            if any(len(p) != 3 or any(type(v) is not int or abs(v) > 10**6 for v in p)
                   for p in mask):
                raise ValueError("invalid point")

    @classmethod
    def create(cls, name, rows):
        return cls(name, tuple(tuple(sorted(tuple(p) for p in row)) for row in rows))

    def encode(self):
        seq = [self.name, len(self.masks)]
        for mask in self.masks:
            seq.append(len(mask))
            seq.extend(v for p in mask for v in p)
        return " ".join(map(str, seq)) + "\n"

    def canonical(self):
        # Remove independent output translations and permutation of outputs.
        return tuple(sorted(tuple(plus(p, tuple(-i for i in mask[0])) for p in mask)
                            for mask in self.masks))

    @property
    def direct(self):
        return sum(len(m) - 1 for m in self.masks)


def check(task, program):
    """Expand coefficients over Z. A set-union check would silently accept overlaps."""
    if program["task"] != task.name or len(program["out"]) != len(task.masks):
        raise ValueError("wrong task or arity")
    if len(program["ops"]) > task.direct:
        raise ValueError("cost exceeds direct implementation")
    polys = [Counter([ZERO])]
    depth = [0]
    bound = max(map(len, task.masks))
    for row in program["ops"]:
        if len(row) != 5 or not all(type(v) is int for v in row):
            raise ValueError("bad instruction")
        a, b, *d = row
        if not (0 <= a < len(polys) and 0 <= b < len(polys)):
            raise ValueError("forward reference")
        poly = polys[a] + Counter({plus(p, d): c for p, c in polys[b].items()})
        if len(poly) > bound or max(poly.values()) > 1:
            raise ValueError("overlap or impossible intermediate")
        polys.append(poly)
        depth.append(1 + max(depth[a], depth[b]))
    for mask, row in zip(task.masks, program["out"], strict=True):
        if len(row) != 4 or not all(type(v) is int for v in row):
            raise ValueError("bad output")
        a, *d = row
        if not 0 <= a < len(polys):
            raise ValueError("invalid root")
        if Counter({plus(p, d): c for p, c in polys[a].items()}) != Counter(mask):
            raise ValueError(f"output mismatch for {task.name}")
    return max(depth)


def evaluate(program, field, site=ZERO, combine=lambda a, b: a + b):
    """Evaluate projected field samples, including translated intermediate arrays."""
    @lru_cache(None)
    def value(i, p):
        if not i:
            return field(p)
        a, b, *d = program["ops"][i - 1]
        return combine(value(a, p), value(b, plus(p, d)))
    return [value(i, plus(site, d)) for i, *d in program["out"]]


def discover(tasks: Iterable[Task], policy="greedy", weights=None, **kwargs):
    tasks = list(tasks)
    args = [str(BIN), "--policy", policy]
    if weights is not None:
        args.extend(["--weights", str(weights)])
    for k, v in kwargs.items():
        args.extend(["--" + k, str(v)])
    output = subprocess.run(args, input="".join(t.encode() for t in tasks),
                            capture_output=True, text=True, check=True)
    results = list(map(json.loads, output.stdout.splitlines()))
    for task, program in zip(tasks, results, strict=True):
        check(task, program)
    return results
