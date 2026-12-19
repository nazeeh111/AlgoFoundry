"""Post-registration diagnostics for the growth experiment.

Rebuild full online losses at every query, omit all source teaching,
and rerank the held-out instances with reversed ties.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import numpy as np

from .grow import N, RANK, errors, feature_matrix, materialize, reconstruct, write
from .grow_test import read, field
from .cactus_compiler import squares, emit
from .matrix import Matrix, validate


def loss(values):
    z = int(values.min())
    i = int(RANK[values[RANK].argmin()])
    perfect = RANK[values[RANK] == 0].tolist()
    return dict(winner=materialize(i), errors=z, perfect=len(perfect),
                digest=sha256(values.astype("<i2").tobytes()).hexdigest())


def reversed_schedule(graph, model):
    live = set(range(len(graph)))
    answer = []
    while live:
        indices = sorted(live)
        remap = {v: t for t, v in enumerate(indices)}
        residual = [{remap[u] for u in graph[i] & live} for i in indices]
        scores = field(model, residual)
        best = max(scores)
        i = max(v for v, z in zip(indices, scores) if z == best)
        answer.append(i)
        live.difference_update(graph[i] | {i})
    return answer


def controls(source, report, destination):
    previous = json.loads(Path("results/compression/source.json").read_bytes())
    d = read(source)
    cumulative = np.zeros(N, np.int16)
    for row in previous:
        cumulative += errors(feature_matrix(reconstruct(row["taps"])), row["savings"])
    if loss(cumulative)["digest"] != d["source"]["loss_sha256"]:
        raise ValueError("source mismatch")
    prefix = np.zeros(N, np.int16)
    path = []
    for query in d["active"]:
        k = query["k"]
        row = d["pool"][k-1]
        mistake = errors(feature_matrix(reconstruct(row["taps"])), row["labels"])
        prefix += mistake
        cumulative += mistake
        main = loss(cumulative)
        if main["winner"] != query["selected"] or main["perfect"] != query["remaining"]:
            raise ValueError("full loss update changed the trajectory")
        path.append(dict(k=k, cumulative=main, pool_prefix=loss(prefix), single=loss(mistake)))
    bare = path[-1]["pool_prefix"]["winner"]
    on_path = field(bare, [{1}, {0, 2}, {1}])
    print("no source", bare, "P3 scores", on_path, flush=True)
    if max(on_path) != on_path[1]:
        raise ValueError("expected counterexample no longer applies")
    fits = dict(base=materialize(d["source"]["initial_ids"][0]),
                one=d["active"][0]["selected"], full=d["selected"])
    rows = []
    for case in json.loads((report/"four.json").read_bytes()):
        q = case["problem"]
        t = Matrix(q["name"], q["n"], q["m"], tuple(map(tuple, q["edges"])))
        tiles, graph = squares(t)
        sol = {}
        for key, m in fits.items():
            picked = reversed_schedule(graph, m)
            prog = emit(t, tiles, picked)
            validate(t, prog)
            if key == "full" and len(prog["ops"]) != case["optimum"]:
                raise ValueError("reverse tie certificate")
            sol[key] = dict(ops=len(prog["ops"]), selected=picked)
        rows.append(dict(k=case["k"], optimum=case["optimum"], reverse=sol))
        print(case["k"], case["optimum"], [r["ops"] for r in sol.values()], flush=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    write(destination, dict(trajectories=path, path_scores=on_path, sensitivity=rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--src", type=Path, default=Path("results/growth"))
    p.add_argument("--report", type=Path, default=Path("results/grow_test"))
    p.add_argument("--out", type=Path, default=Path("build/growth-controls.json"))
    args = p.parse_args()
    controls(args.src, args.report, args.out)
