"""Exact finite specialization of the two-round incidence network on grids."""
from __future__ import annotations
from itertools import combinations_with_replacement
import heapq
import json
from pathlib import Path

from .grid import corners, neighbors, from_faces


def signature(v, adj):
    return tuple(sorted(len(adj[u]) for u in adj[v]))


def signatures():
    for degree in range(5):
        yield from combinations_with_replacement(range(1, 5), degree)


def representative(sig):
    """The center is action zero. Only two hops can influence its logit."""
    groups = [[0, 1, 2, 3]]
    n = 4
    for pos, degree in enumerate(sig):
        groups.append([pos, n, n+1, n+2])
        n += 3
        for offset in range(1, degree):
            a = n+3*(offset-1)
            groups.append([n-offset, a, a+1, a+2])
        n += 3*(degree-1)
    return {"g": groups, "ids": [0], "costs": [0]}


def compile_scores(weights):
    """Compile the 70 possible signatures, including unrealizable ones."""
    from .graph import Batch, forward
    import numpy as np
    keys = list(signatures())
    b = Batch([representative(key) for key in keys])
    logits = forward(weights,b)[0][b.ids[:,0]]
    rounded = np.copysign(np.floor(np.abs(logits)*1e6+.5),logits)
    return {k:int(y) for k,y in zip(keys, rounded, strict=True)}


def save_table(table, file):
    Path(file).write_text(json.dumps([[list(k),v] for k,v in table.items()],indent=None)+"\n")


def load_table(file):
    table = {tuple(k):v for k,v in json.loads(Path(file).read_text())}
    if set(table)!=set(signatures()) or not all(type(v) is int for v in table.values()):
        raise ValueError("not a degree table")
    return table


def choose(grid, table, seed=None, audit=False):
    """Use a verified AF3 table for unrestricted deterministic grid decisions.

    Heap ties use the lexicographically first forward pair of input labels.
    Only vertices within two conflict edges of a deletion can change score.
    """
    faces = grid.faces
    src,_ = grid.labels(seed)
    adj = {p:{q for q in neighbors(p) if q in faces} for p in faces}
    pairs = {p:tuple(sorted(src[t] for t in corners(p) if t in src)) for p in faces}
    queue = []
    def rank(p):
        return -table[signature(p,adj)],pairs[p],p
    for p in faces:
        heapq.heappush(queue,rank(p))
    chosen = []
    while adj:
        item = heapq.heappop(queue)
        p = item[-1]
        if p not in adj or rank(p)!=item:
            continue
        if audit and item!=min(map(rank,adj)):
            raise ValueError("priority queue lost best face")
        chosen.append(p)
        deleted = adj[p] | {p}
        one = set()
        for v in deleted:
            for u in adj[v]-deleted:
                adj[u].remove(v)
                one.add(u)
            del adj[v]
        affected = one | set().union(*(adj[u] for u in one))
        for u in affected:
            heapq.heappush(queue,rank(u))
    return chosen


def specialize(grid, table, name="patch", seed=None):
    selected = choose(grid, table, seed)
    return from_faces(grid,selected,name,seed),selected


def verified_table(weights_path):
    """Require native agreement for every ordered local pattern."""
    from .core import ROOT
    from .graph import load
    import subprocess
    output = subprocess.check_output([str(ROOT/"build/table"),str(weights_path)], text=True)
    native = {tuple(k):v for k,v in json.loads(output)}
    reference = compile_scores(load(weights_path))
    if native != reference:
        raise ValueError("native and NumPy priority tables disagree")
    return reference
