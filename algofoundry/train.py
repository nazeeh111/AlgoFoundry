"""Listwise policy improvement from counterfactual program executions.

Only NumPy is needed. The native solver and the checker need no ML runtime.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import numpy as np

from .core import BIN, discover
from .tasks import corpus


def init(seed):
    rng = np.random.default_rng(seed)
    return [rng.normal(0, .42, (32, 32)), rng.uniform(-.2, .2, 32),
            rng.normal(0, .25, 32)]


def save(params, file):
    # A single affine/ReLU/scalar head. Axis order is fixed by the AF1 format.
    packed = np.concatenate([w.ravel() for w in params])
    if not np.isfinite(packed).all():
        raise ValueError("bad checkpoint")
    file.write_text("AF1\n" + "\n".join(format(x, ".12g") for x in packed) + "\n")


def load(file):
    with open(file) as f:
        if f.readline().strip() != "AF1":
            raise ValueError("incompatible model")
        w = np.loadtxt(f)
    if w.size != 1088 or not np.isfinite(w).all():
        raise ValueError("invalid weights")
    return [w[:1024].reshape(32, 32), w[1024:1056], w[1056:]]


def experience(tasks, seed, weights=None, width=10):
    args = [str(BIN), "--labels", "--seed", str(seed), "--width", str(width)]
    if weights:
        args += ["--policy", "net", "--weights", str(weights)]
    out = subprocess.run(args, input="".join(t.encode() for t in tasks),
                         text=True, capture_output=True, check=True)
    rows = [json.loads(x) for x in out.stdout.splitlines()]
    log = [line.split() for line in out.stderr.splitlines() if line.strip()]
    if [t.name for t in tasks] != [r[0] for r in log]:
        raise ValueError("incomplete native experience log")
    return rows, dict(zip(["states", "pairs", "completions"],
                          map(sum, zip(*[list(map(int, r[1:])) for r in log]))))


def tensorize(rows, shuffle=False, seed=0):
    rng = np.random.default_rng(seed)
    informative = [r for r in rows if max(r["costs"]) > min(r["costs"])]
    width = max(len(r["x"]) for r in informative)
    x = np.zeros((len(informative), width, 32))
    delta = np.full((len(informative), width), np.inf)
    for i, r in enumerate(informative):
        n = len(r["x"])
        x[i, :n] = np.array(r["x"]) / 4096
        y = np.array(r["costs"])
        if shuffle:
            rng.shuffle(y)
        delta[i, :n] = y - y.min()
    return x, delta


def softmax(u):
    z = np.exp(u - u.max(axis=1, keepdims=True))
    return z / z.sum(axis=1, keepdims=True)


def loss_grad(params, x, delta, beta=1.4):
    w, b, v = params
    batch, k, d = x.shape
    features = x.reshape(-1, d)
    hidden = np.maximum(features @ w.T + b, 0)
    logits = (hidden @ v).reshape(batch, k)
    logits[~np.isfinite(delta)] = -np.inf
    p = softmax(logits)
    q = softmax(-beta * delta)
    loss = -np.sum(q * np.log(np.maximum(p, 1e-200))) / batch
    dy = ((p - q) / batch).ravel()
    dz = (dy[:, None] * v) * (hidden > 0)
    return loss, [dz.T @ features, dz.sum(axis=0), hidden.T @ dy]


def update(params, rows, epochs, seed, shuffle=False, batch=64, rate=.012, mask=None):
    rng = np.random.default_rng(seed)
    x, delta = tensorize(rows, shuffle, seed)
    if mask is not None:
        x *= mask
        params[0] *= mask
    m, v = ([np.zeros_like(a) for a in params] for _ in range(2))
    step = 0
    history = []
    for epoch in range(epochs):
        loss = 0
        indices = rng.permutation(len(x))
        for start in range(0, len(x), batch):
            idx = indices[start:start+batch]
            step += 1
            obj, grads = loss_grad(params, x[idx], delta[idx])
            loss += obj * len(idx)
            for j, grad in enumerate(grads):
                m[j] = .9 * m[j] + .1 * grad
                v[j] = .999 * v[j] + .001 * grad * grad
                params[j] -= rate * (m[j] / (1 - .9**step)) / (
                    np.sqrt(v[j] / (1 - .999**step)) + 1e-8)
        history.append(round(float(loss / len(x)), 8))
    return {"informative": len(x), "steps": step, "epoch_loss": history}


def pilot(path):
    start = time.monotonic()
    path.mkdir(parents=True, exist_ok=True)
    train = corpus(["drop", "walk", "taps", "tiles"], 256, 31)
    dev = corpus(["jagged"], 80, 71, train)
    log = {"training_tasks": len(train), "development_tasks": len(dev)}
    params = init(41)
    save(params, path / "initial.af")
    rows, meter = experience(train, 1)
    log.update(experience=meter, states=len(rows))
    log.update(update(params, rows, 30, 75))
    save(params, path / "pilot.af")
    log["dev"] = {}
    for label in ["initial", "greedy", "look", "pilot", "rollout"]:
        model = label in ["initial", "pilot"]
        progs = discover(dev, "net" if model else label, path / (label + ".af") if model else None)
        log["dev"][label] = dict(cost=sum(len(p["ops"]) for p in progs),
                                 pairs=sum(p["pairs"] for p in progs),
                                 completions=sum(p["completions"] for p in progs))
    log["data_sha256"] = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    print(json.dumps(log, indent=2), flush=True)
    (path / "pilot.json").write_text(json.dumps(log, indent=2) + "\n")
    print("elapsed", time.monotonic() - start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("build/pilot"))
    pilot(parser.parse_args().out)
