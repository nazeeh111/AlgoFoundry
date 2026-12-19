"""Train AF2 with terminal counterfactual rankings and progressive data collection."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import time
import numpy as np

from .development import development, phase
from .matrix import native, synthesize
from .train import loss_grad

D = H = 48
METRICS = ["states", "pairs", "completions", "visits", "profile", "predictions", "cpu_us"]


def fingerprint(data):
    return sha256(data).hexdigest()


def initialize(seed):
    rng = np.random.default_rng(seed)
    return [rng.normal(0, .35, (H, D)), rng.uniform(-.15, .15, H), rng.normal(0, .15, H)]


def save(params, path):
    v = np.concatenate([x.ravel() for x in params])
    if not np.isfinite(v).all():
        raise ValueError("nonfinite weights")
    text = "AF2\n" + "\n".join(format(float(x), ".12g") for x in v) + "\n"
    path.write_text(text)


def load(path):
    with open(path) as file:
        if file.readline().strip() != "AF2":
            raise ValueError("bad weights")
        v = np.loadtxt(file)
    if v.size != H * (D+2) or not np.isfinite(v).all():
        raise ValueError("incomplete checkpoint")
    return [v[:H*D].reshape(H, D), v[H*D:-H], v[-H:]]


def collect(tasks, seed, weights=None, **kwargs):
    response = native(tasks, "net" if weights else "greedy", weights=weights, seed=seed,
                      labels=True, **kwargs)
    rows = [json.loads(x) for x in response.stdout.splitlines()]
    log = [x.split() for x in response.stderr.splitlines() if x]
    if [t.name for t in tasks] != [r[0] for r in log]:
        raise ValueError("partial training log")
    cost = dict(zip(METRICS, map(sum, zip(*[list(map(int, r[1:])) for r in log])), strict=True))
    cost.update(tasks=len(tasks), decisions=len(rows),
                digest=fingerprint(response.stdout.encode()),
                input_digest=fingerprint("".join(t.encode() for t in tasks).encode()))
    return rows, cost


def fit(params, rows, seed, epochs=10, batch=96, rate=.008, control=None, beta=1.6):
    informative = [r for r in rows if max(r["costs"]) > min(r["costs"])]
    n = len(informative)
    k = max(len(r["x"]) for r in informative)
    x = np.zeros((n, k, D))
    delta = np.full((n, k), np.inf)
    for i, r in enumerate(informative):
        size = len(r["x"])
        x[i, :size] = np.array(r["x"]) / 4096.
        y = np.array(r["costs"])
        if control == "shuffled":
            np.random.default_rng(seed + i).shuffle(y)
        delta[i, :size] = y - y.min()
    if control == "local":
        x[:, :, 8:] = 0
        params[0][:, 8:] = 0
    if control == "no_caps":
        x[:, :, 8:16] = 0
        params[0][:, 8:16] = 0
        x[:, :, -1] = 0
        params[0][:, -1] = 0
    if control == "linear":
        params[0][:] = np.eye(D)
        params[1][:] = 0
    rng = np.random.default_rng(seed)
    avg, sq = ([np.zeros_like(a) for a in params] for _ in range(2))
    step, history = 0, []
    for _ in range(epochs):
        indices = rng.permutation(n)
        loss = 0.
        for start in range(0, n, batch):
            idx = indices[start:start+batch]
            step += 1
            obj, grads = loss_grad(params, x[idx], delta[idx], beta)
            loss += obj * len(idx)
            for j, grad in enumerate(grads):
                if control == "linear" and j < 2:
                    continue
                avg[j] = .9 * avg[j] + .1 * grad
                sq[j] = .999 * sq[j] + .001 * grad * grad
                params[j] -= rate * (avg[j] / (1 - .9**step)) / (
                    np.sqrt(sq[j] / (1 - .999**step)) + 1e-8)
        history.append(round(float(loss / n), 8))
    return dict(steps=step, examples=n, losses=history)


def score(dev, policy, weights=None, **kwargs):
    ps = synthesize(dev, policy, weights=weights, **kwargs)
    return {"jagged": sum(len(p["ops"]) for p in ps[:80]),
            "disk": [len(p["ops"]) for p in ps[80:]],
            **{field: sum(p[field] for p in ps) for field in METRICS}}


def pilot(dst):
    dst.mkdir(exist_ok=True, parents=True)
    dev = development()
    examples = []
    model = initialize(135)
    report = {}
    before = dst / "start.af"
    save(model, before)
    for policy in ["greedy", "cap", "mass", "look", "net"]:
        report[policy] = score(dev, policy, before if policy == "net" else None)
        print(policy, report[policy], flush=True)
    for stage, n in enumerate([256, 512, 384]):
        t = phase(stage, n, 112+stage)
        records, cost = collect(t, 32+stage, before if stage else None,
                                teacher="greedy" if stage < 2 else "look",
                                sample=1 if stage < 2 else .45)
        examples.extend(records)
        print("experience", stage, cost, flush=True)
        start = time.process_time()
        metrics = fit(model, examples, 903+stage, epochs=18, rate=.01/(stage+1))
        metrics["cpu_s"] = round(time.process_time() - start, 5)
        before = dst / f"pilot{stage}.af"
        save(model, before)
        model = load(before)
        result = score(dev, "net", before)
        report[f"phase{stage}"] = dict(cost=cost, training=metrics, result=result)
        (dst / "progress.json").write_text(json.dumps(report, indent=2) + "\n")
        print("evaluation", stage, result, flush=True)
    for policy, opt in [("roll", {}), ("greedy", {"attempts": 8}), ("uct", {"attempts": 8}),
                        ("net", {"weights": before, "attempts": 2, "temp": .5})]:
        report["extra_" + policy] = score(dev, policy, **opt)
        print(policy, report["extra_" + policy], flush=True)
    (dst / "progress.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("build/development"))
    pilot(parser.parse_args().out)
