"""Fit and check an exact integer ranking model on subproblems of the training course."""
from hashlib import sha256
from pathlib import Path
from subprocess import run
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.gaterank import FEATURES, row, predict
from algofoundry.gatecodec import ensure
from bench.gate_fit import MODEL, encoded, scan
from bench.gate_sources import STAGES, training

RANK = Path("model/gate-risk.json")
FIT = Path("results/gates/risk.json")
ROUNDS = 20


def learn(scan_path, boost_path, tasks, stops, models, progress=False):
    weights, runs = {}, []
    for label, end in zip(STAGES, stops, strict=True):
        library = list(map(tuple, models[label]))
        records = scan(scan_path, tasks[:end], library)
        n = end*len(library)
        raw = bytearray(f"{n} {len(FEATURES)} {ROUNDS}\n".encode())
        for y, known in zip(tasks[:end], records, strict=True):
            for x, truth in zip(row(y, library), known, strict=True):
                ensure(truth >= x[0], "partial lower bound")
                raw.append(truth-x[0])
                raw.extend(x)
        model = json.loads(run([boost_path], input=raw, stdout=-1, check=True).stdout)
        weights[label] = model
        stride = len(FEATURES)+1
        start = len(raw)-n*stride
        ensure(start == raw.index(10)+1, "feature count")
        costs = [0, 0, 0, 0, 0, 0]
        for i, truth in enumerate(records):
            x0 = start+i*stride*len(library)
            xs = [raw[p+1:p+stride] for p in range(x0, x0+stride*len(library), stride)]
            for j, r in enumerate((0, 1, 4, 10, ROUNDS)):
                k = min(range(len(xs)), key=lambda a: predict(xs[a], model[:r]))
                costs[j] += truth[k]
            costs[-1] += min(truth)
        runs.append(dict(stage=label, tiles=end, calls=n, features=sha256(raw).hexdigest(),
                         proposals=costs, weights=sha256(encoded(model)).hexdigest()))
        if progress:
            print("Fit", label, n, "labels. First choices", costs, "bytes", len(encoded(model)))
    return weights, runs


if __name__ == "__main__":
    y, _, ends, _ = training()
    model = json.loads(MODEL.read_bytes())
    paths = [str(Path(p).resolve()) for p in sys.argv[1:3]]
    a, b = learn(*paths, y, ends, model, True)
    ensure(encoded(a) == RANK.read_bytes() and encoded(b) == FIT.read_bytes(), "rank fit changed")
