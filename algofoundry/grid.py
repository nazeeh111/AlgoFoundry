"""Optimal neighbor sums on any finite subgraph of the ordinary square grid."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from random import Random
from .matrix import Matrix, validate


def neighbors(p):
    x, y = p
    return ((x-1, y), (x+1, y), (x, y-1), (x, y+1))


def parity(p):
    return sum(p) % 2


def corners(cell):
    x, y = cell
    return ((x,y), (x+1,y), (x+1,y+1), (x,y+1))


def sides(cell):
    pts = corners(cell)
    return tuple(tuple(sorted((pts[i-1], pts[i]))) for i in range(4))


@dataclass(frozen=True)
class Grid:
    """An edge may be missing even when both of its endpoints are present."""
    bonds: frozenset
    source: int = 0

    def __post_init__(self):
        if not self.bonds or self.source not in (0, 1):
            raise ValueError("need edges and a source color")
        if any(a >= b or b not in neighbors(a) or any(type(x) is not int for x in a+b)
               for a,b in self.bonds):
            raise ValueError("not a square grid")

    @classmethod
    def from_pixels(cls, pixels, source=0):
        pixels = set(pixels)
        return cls(frozenset((p, q) for p in pixels for q in neighbors(p)
                             if p < q and q in pixels), source)

    @property
    def faces(self):
        return {a for a,b in self.bonds if a[1]==b[1] and all(s in self.bonds for s in sides(a))}

    def labels(self, seed=None):
        vertices = {p for e in self.bonds for p in e}
        src = sorted(p for p in vertices if parity(p)==self.source)
        dst = sorted(vertices.difference(src))
        if seed is not None:
            rng = Random(seed)
            rng.shuffle(src)
            rng.shuffle(dst)
        return ({p:i for i,p in enumerate(src)}, {p:i for i,p in enumerate(dst)})

    def matrix(self, name, seed=None):
        src,dst = self.labels(seed)
        entries = []
        for a,b in self.bonds:
            if a in dst:
                a,b = b,a
            entries.append((dst[b],src[a],0,0,0))
        return Matrix(name,len(src),len(dst),tuple(sorted(entries)))


def matching_cover(faces):
    """Layered augmenting paths, then alternating reachability.

    The returned pair is itself a checkable certificate of maximum cardinality.
    """
    left = {p: tuple(q for q in neighbors(p) if q in faces)
            for p in sorted(faces) if not parity(p)}
    lmate, rmate = {}, {}
    inf = len(left)+1
    while True:
        dist = {p:0 if p not in lmate else inf for p in left}
        queue = deque(p for p in left if p not in lmate)
        limit = inf
        while queue:
            p = queue.popleft()
            if dist[p] >= limit:
                continue
            for q in left[p]:
                if q not in rmate:
                    limit = dist[p]+1
                elif dist[rmate[q]] == inf:
                    dist[rmate[q]] = dist[p]+1
                    queue.append(rmate[q])
        if limit == inf:
            break
        it = {p: iter(adj) for p,adj in left.items()}
        for root in left:
            if root in lmate:
                continue
            path = [root]
            while path:
                p = path[-1]
                for q in it[p]:
                    if q not in rmate:
                        if dist[p]+1 != limit:
                            continue
                        while path:
                            u = path.pop()
                            old = lmate.get(u)
                            lmate[u],rmate[q] = q,u
                            q = old
                        break
                    v = rmate[q]
                    if dist[v] == dist[p]+1 and dist[v]<limit:
                        path.append(v)
                        break
                else:
                    dist[p] = inf
                    path.pop()
    seen = set(left).difference(lmate)
    queue = deque(sorted(seen))
    while queue:
        p = queue.popleft()
        for q in left[p]:
            if q not in seen and lmate.get(p) != q:
                if q not in rmate:
                    raise ArithmeticError("augmenting path left")
                seen.add(q)
                v = rmate[q]
                if v not in seen:
                    seen.add(v)
                    queue.append(v)
    cover = (set(left)-seen) | (seen-set(left))
    return sorted(lmate.items()), sorted(cover)


def verify_cover(faces, matching, cover):
    """Proof of optimality uses no call to the matching algorithm."""
    chosen = {tuple(v) for v in cover}
    if len(chosen) != len(cover) or not chosen <= faces:
        raise ValueError("invalid cover")
    used = set()
    for edge in matching:
        p,q = map(tuple, edge)
        if (p not in faces or q not in faces or p in used or q in used
                or p not in neighbors(q)):
            raise ValueError("invalid matching")
        used.update([p,q])
    free = faces - chosen
    if any(q in free for p in free for q in neighbors(p)):
        raise ValueError("uncovered conflict")
    if len(matching) != len(chosen):
        raise ValueError("duality gap")
    return faces - chosen


def exact(grid, name="patch", seed=None):
    matching,cover = matching_cover(grid.faces)
    selected = verify_cover(grid.faces, matching,cover)
    program = from_faces(grid, selected, name, seed)
    certificate = {"matching":matching, "cover":cover, "selected":sorted(selected)}
    return program, certificate


def from_faces(grid, selected, name="patch", seed=None):
    """Schedule one shared sum per selected face and finish each target."""
    selected = set(selected)
    if not selected <= grid.faces:
        raise ValueError("absent face")
    src,dst = grid.labels(seed)
    rows = [[] for _ in dst]
    ops, used = [],set()
    for p in sorted(selected):
        for e in sides(p):
            if e in used:
                raise ValueError("shared bond")
            used.add(e)
        a,b = sorted(src[v] for v in corners(p) if v in src)
        for v in corners(p):
            if v in dst:
                rows[dst[v]].append(len(src)+len(ops))
        ops.append([a,b,0,0,0])
    for a,b in sorted(grid.bonds-used):
        if a in dst:
            a,b = b,a
        rows[dst[b]].append(src[a])
    out = []
    for row in rows:
        acc = row[0]
        for j in row[1:]:
            ops.append([acc,j,0,0,0])
            acc = len(src)+len(ops)-1
        out.append([acc,0,0,0])
    p = {"task":name, "inputs":len(src), "ops":ops, "out":out}
    validate(grid.matrix(name,seed),p)
    if len(ops) != len(grid.bonds)-len(dst)-len(selected):
        raise ArithmeticError("wrong saving")
    return p
