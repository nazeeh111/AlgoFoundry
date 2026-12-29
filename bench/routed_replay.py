"""Compile exact chronological replay for a fixed five-feature perceptron.

Training generates signed placements through magnitude five. It never
receives the universal graph, the equality-plane proof or transfer labels.
"""
from argparse import ArgumentParser
from collections import Counter, deque
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import SUBSETS, require
from algofoundry.routed_replay import direction
from bench.routed_train import pack, trial

WEIGHTS = Path("model/routed-replay.json")
RECORD = Path("results/routed/replay.zlib")
PROJECTION = Path("model/routed.json")
ZERO = (0,)*5
LIMIT = 256


def source():
    """Use all placements and signs to identify the distinct projected inputs."""
    parent = json.loads(PROJECTION.read_bytes())
    require(parent["mask"] == 31 and parent["subsets"] == list(SUBSETS), "feature order")
    samples = {}
    for v in sorted(product(range(1,6), repeat=3), key=lambda x: (max(x), x)):
        task = trial(v)
        if "edges" not in task:
            continue
        keys = tuple(sorted({direction(x, y) for x,y,*_ in task["edges"]}))
        samples.setdefault(keys, []).append(v)
    return samples


def explore(alphabet):
    """Reachability search with identical input constraints and fit requests shared."""
    codes = sorted(set().union(*alphabet))
    decode = dict(zip(range(243), product((-1,0,1), repeat=5), strict=True))
    rays = [decode[k] for k in codes]
    inputs = [sum(1 << codes.index(k) for k in task) for task in alphabet]
    fits = []

    @lru_cache(None)
    def negative(w):
        ordered = sorted((sum(a*b for a,b in zip(w,d,strict=True)),j) for j,d in enumerate(rays))
        return [(1 << j, j, tuple(a+b for a,b in zip(w,rays[j],strict=True)))
                for score,j in ordered if score <= 0]

    @lru_cache(None)
    def optimize(history, before):
        w, steps = before, []
        for step in range(LIMIT+1):
            move = next(((j,t) for flag,j,t in negative(w) if flag & history), None)
            if move is None:
                fits.append([history,before,steps])
                return w
            if step == LIMIT:
                break
            k, w = move
            steps.append(k)
        raise ArithmeticError("fit exhausted")

    seed = (0, ZERO)
    seen = {seed: 0}
    todo = deque([seed])
    rows = []
    while todo:
        old, w = todo.popleft()
        line = []
        for incoming in inputs:
            complete = old | incoming
            target = (complete, optimize(complete, w))
            if target not in seen:
                todo.append(target)
                seen[target] = len(seen)
            line.append(seen[target])
        rows.append(line)
    return list(seen), rows, fits


def minimize(rows, observations):
    """Moore refinement. States get numbers from the first reachable representative."""
    def partition(keys):
        names = {}
        return [names.setdefault(k, len(names)) for k in keys]

    color = partition(observations)
    sizes = [len(set(color))]
    while True:
        finer = partition((c, tuple(color[i] for i in row)) for c,row in zip(color,rows,strict=True))
        if finer == color:
            break
        color = finer
        sizes.append(len(set(color)))
    representatives = [color.index(c) for c in range(sizes[-1])]
    table = [[color[j] for j in rows[i]] for i in representatives]
    labels = [observations[i] for i in representatives]
    return dict(outputs=labels, transitions=table), dict(depths=sizes, class_ids=color)


def compile_replay():
    tasks = source()
    alphabet = list(tasks)
    raw, rows, fits = explore(alphabet)
    weights = [w for _,w in raw]
    advice = [int(c+e > a) - int(c+e < a) for a,b,c,d,e in weights]
    machines, proofs = {}, {}
    for label, result in (("weights",weights), ("advice",advice),
                          ("success",[int(x == 1) for x in advice])):
        machines[label], proofs[label] = minimize(rows, result)
    model = dict(alphabet=alphabet, machines=machines, mask=31)
    log = dict(groups=list(tasks.values()), states=raw, fits=fits, partitions=proofs,
               edges_digest=sha256(pack(rows)).hexdigest(), limit=LIMIT)
    return model, log


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    model, log = compile_replay()
    data, history = pack(model), pack(log)
    if args.record:
        require(not WEIGHTS.exists() and not RECORD.exists(), "existing archive")
        with WEIGHTS.open("xb") as f:
            f.write(data)
        with RECORD.open("xb") as f:
            f.write(zlib.compress(history, 9))
    require(WEIGHTS.read_bytes() == data and zlib.decompress(RECORD.read_bytes()) == history,
            "changed model or replay path")
    print("model", len(data), sha256(data).hexdigest())
    print("reachable", len(log["states"]), "fit calls", len(log["fits"]),
          "actual updates", sum(len(x[-1]) for x in log["fits"]))
    print("training bytes", len(history), "stored", RECORD.stat().st_size)
    for key, spec in model["machines"].items():
        print(key, log["partitions"][key]["depths"], "max per label",
              max(Counter(spec["outputs"]).values()))
