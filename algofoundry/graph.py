"""A trainable proposer on anonymous incidence hypergraphs.

No vertex label, direction, coordinate or stored program reaches a scalar
score. The candidate builder and deterministic tie breaker do see geometry.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path
import time
import numpy as np

from .learn import METRICS, fingerprint
from .matrix import native
from .train import softmax

H = 8
LAYERS = 2
NAMES = ["bias", "scale"]
for l in range(LAYERS):
    NAMES += [f"block{l}.{n}" for n in ["vertex", "skip", "action", "v_bias",
                                       "v_scale", "a_bias", "a_scale"]]
NAMES += ["head", "size_head"]


def init(seed):
    rng = np.random.default_rng(seed)
    vector = lambda: rng.normal(0, .22, H)
    w = [vector(), vector()]
    for _ in range(LAYERS):
        w.extend(rng.normal(0, .30, (H, H)) for _ in range(3))
        w.extend(vector() for _ in range(4))
    return w + [vector(), rng.normal(0, .22, 1)]


def save(w, path):
    values = np.concatenate([a.ravel() for a in w])
    if not np.isfinite(values).all() or len(values) != 473:
        raise ValueError("bad policy")
    data = "AF3\n" + "\n".join(format(float(z), ".14g") for z in values) + "\n"
    Path(path).write_text(data)
    return fingerprint(data.encode())


def load(path):
    with open(path) as f:
        if f.readline().strip() != "AF3":
            raise ValueError("expected AF3")
        values = np.loadtxt(f)
    w = init(0)
    if sum(x.size for x in w) != values.size or not np.isfinite(values).all():
        raise ValueError("missing or non-finite parameter")
    offset = 0
    for a in w:
        a[:] = values[offset:offset + a.size].reshape(a.shape)
        offset += a.size
    return w


class Batch:
    """One disjoint union of decision graphs with listwise targets."""

    def __init__(self, rows, beta=1.8):
        n = len(rows)
        k = max(len(r["ids"]) for r in rows)
        ids = np.zeros((n, k), dtype=np.int64)
        costs = np.full((n, k), np.inf)
        vertex, cardinality = [], []
        v = 0
        for i, r in enumerate(rows):
            m = len(r["ids"])
            ids[i, :m] = np.array(r["ids"]) + len(cardinality)
            costs[i, :m] = r["costs"]
            # Drop isolated entries. They have no influence on any choice.
            relabel = {}
            for group in r["g"]:
                cardinality.append(len(group))
                for j in group:
                    vertex.append(v + relabel.setdefault(j, len(relabel)))
            v += len(relabel)
        self.ids = ids
        self.targets = softmax(-beta * (costs - costs.min(axis=1, keepdims=True)))
        self.mask = ~np.isfinite(costs)
        count = np.array(cardinality)
        self.vertex = np.array(vertex)
        self.action = np.repeat(np.arange(len(count)), count)
        degree = np.bincount(self.vertex)
        self.i = np.argsort(self.vertex, kind="stable")
        self.j = np.cumsum(degree) - degree
        self.k = np.cumsum(count) - count
        self.dv = degree[:, None]
        self.da = count[:, None]
        self.u = np.log2(self.dv)
        self.t = np.log2(.25 * self.da)

    def to_vertices(self, z):
        return np.add.reduceat(z[self.action[self.i]], self.j, axis=0)

    def to_actions(self, v):
        return np.add.reduceat(v[self.vertex], self.k, axis=0)


def forward(w, batch):
    t, u = batch.t, batch.u
    z = np.tanh(w[0] + w[1] * t)
    hist = []
    for l in range(LAYERS):
        a = 2 + 7*l
        wv, ws, wa, bv, sv, ba, sa = w[a:a+7]
        pool = batch.to_vertices(z) / batch.dv
        v = np.tanh(pool @ wv + bv + u * sv)
        mean = batch.to_actions(v) / batch.da
        hist.append((z, pool, v, mean))
        z = np.tanh(z @ ws + mean @ wa + ba + t * sa)
    scores = z @ w[-2] + t[:, 0]*w[-1][0]
    return scores, z, hist


def objective(w, batch):
    scores, z, hist = forward(w, batch)
    y = scores[batch.ids]
    y[batch.mask] = -np.inf
    p = softmax(y)
    q = batch.targets
    loss = -np.sum(q * np.log(np.maximum(p, 1e-200))) / len(p)
    grad = [None]*len(w)
    dr = np.bincount(batch.ids.ravel(), ((p-q)/len(p)).ravel(), minlength=len(z))
    grad[-2] = z.T @ dr
    grad[-1] = batch.t.T @ dr
    dz = dr[:, None] * w[-2]
    for l in reversed(range(LAYERS)):
        start = 2 + 7*l
        wv, ws, wa = w[start:start+3]
        old, pool, v, mean = hist[l]
        da = dz * (1-z*z)
        dv = batch.to_vertices((da @ wa.T) / batch.da) * (1-v*v)
        grad[start:start+7] = [pool.T @ dv, old.T @ da, mean.T @ da, dv.sum(0),
                               (dv * batch.u).sum(0), da.sum(0), (da * batch.t).sum(0)]
        dz = da @ ws.T + batch.to_actions((dv @ wv.T) / batch.dv)
        z = old
    d0 = dz * (1-z*z)
    grad[0] = d0.sum(0)
    grad[1] = (d0 * batch.t).sum(0)
    return float(loss), grad


def train(w, records, seed, epochs=9, batch_size=64, lr=.012, beta=1.8, control=""):
    """Batches are fixed within each phase. Adam moments reset at phase boundaries."""
    records = [r for r in records if len(set(r["costs"])) > 1]
    rng = np.random.default_rng(seed)
    indices = rng.permutation(len(records))
    if control == "shuffled":
        shuffler = np.random.default_rng(seed+9162)
        records = [dict(r, costs=shuffler.permutation(r["costs"])) for r in records]
    if control == "size":
        records = [dict(r, g=disconnect(r["g"])) for r in records]
    batches = [Batch([records[j] for j in indices[i:i+batch_size]], beta)
               for i in range(0, len(records), batch_size)]
    if not batches:
        raise ValueError("no counterfactual variation")
    m, v = ([np.zeros_like(x) for x in w] for _ in range(2))
    step = 0
    losses = []
    for _ in range(epochs):
        total = 0.
        for idx in rng.permutation(len(batches)):
            b = batches[idx]
            obj, grad = objective(w, b)
            total += obj*len(b.ids)
            step += 1
            for j, g in enumerate(grad):
                m[j] = .9*m[j] + .1*g
                v[j] = .999*v[j] + .001*g*g
                w[j] -= lr*(m[j]/(1-.9**step)) / (np.sqrt(v[j]/(1-.999**step))+1e-8)
        losses.append(round(total / len(records), 9))
    return {"examples": len(records), "steps": step, "loss": losses}


def disconnect(groups):
    offset, result = 0, []
    for g in groups:
        result.append(list(range(offset, offset+len(g))))
        offset += len(g)
    return result


def collect(tasks, seed, weights, path=None, **kwargs):
    t0 = time.monotonic()
    out = native(tasks, "graph", seed=seed, labels=True, weights=weights, **kwargs)
    data = out.stdout.encode()
    log = [s.split() for s in out.stderr.splitlines() if s]
    if [t.name for t in tasks] != [r[0] for r in log]:
        raise ValueError("incomplete teacher logs")
    rows = [json.loads(s) for s in data.splitlines()]
    if path:
        Path(path).write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
    totals = dict(zip(METRICS, map(sum, zip(*[list(map(int, r[1:])) for r in log])), strict=True))
    totals.update(tasks=len(tasks), decisions=len(rows), sha256=fingerprint(data),
                  inputs=fingerprint("".join(t.encode() for t in tasks).encode()),
                  wall_s=round(time.monotonic()-t0, 3))
    return rows, totals
