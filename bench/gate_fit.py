"""Reproduce the 32-entry learned integer program dictionaries and histories."""
from hashlib import sha256
from pathlib import Path
from struct import pack
from subprocess import run
from time import monotonic, process_time
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.gatecodec import shape, fit, ensure
from algofoundry.gatelearn import basic, combinations, cover, dictionary, plain
from bench.gate_sources import training, STAGES

MODEL = Path("model/gates.json")
JOURNAL = Path("results/gates/learning.json")


def encoded(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True)+"\n").encode()


def scan(binary, y, library):
    def block(x):
        return pack("<64i", *x)
    data = pack("<II", len(library), len(y))
    data += b"".join(block(shape(p)) for p in library)
    data += b"".join(map(block, y))
    result = run([binary], input=data, stdout=-1, check=True).stdout
    n = len(library)
    ensure(len(result) == n*len(y), "short label stream")
    rows = [result[i:i+n] for i in range(0, len(result), n)]
    for i in range(len(rows)):
        j = (6353*i+47) % n
        answer = fit(y[i], shape(library[j]))
        ensure(rows[i][j] == min(answer.width, 16), (i, j, "label disagrees"))
    return rows


def record(rows):
    return sha256(b"".join(rows)).hexdigest()


def train(binary, progress=False):
    y, names, ends, sources = training()
    if progress:
        print("Unique tiles", ends)
    simple = basic()
    labels = scan(binary, y, simple)
    seen = {p: j for j, p in enumerate(simple)}
    old = [seen[p] for p in plain()]
    model = {"plain": plain()}
    stages = []
    for level, stop in zip(STAGES, ends, strict=True):
        active = labels[:stop]
        units, bound = dictionary(active)
        parts, start = cover(units, 25)
        atomic, _ = cover(units, 32, True)
        invented = combinations(simple, parts)
        extra = scan(binary, y[:stop], invented)
        expanded = [u+v for u, v in zip(active, extra, strict=True)]
        menu = simple+invented
        masks, full = dictionary(expanded)
        selected, log = cover(masks, 32, True)
        model[level] = [menu[i] for i in selected]
        model[level+"_single"] = [simple[i] for i in atomic]

        def cost(ids):
            return sum(min(row[i] for i in ids) for row in expanded)

        flat = cost([0])
        ensure(flat-cost(selected) == log[-1][-1], "accounting mismatch")
        info = dict(stage=level, tasks=stop, calls=stop*len(invented), labels=record(extra),
                    construct=start, changes=log, composed=sum(j >= len(simple) for j in selected),
                    widths=dict(line=flat, plain=cost(old), single=cost(atomic), learned=cost(selected),
                                full=flat-full, atoms=flat-bound))
        stages.append(info)
        if progress:
            print(level, info["composed"], "compositions", info["widths"])
    journal = dict(course=sources, tasks=sha256(encoded(names)).hexdigest(), atomic=record(labels),
                   basic_calls=len(y)*len(simple), stages=stages)
    return model, journal, y, names, ends


def verify(binary):
    start, cpu = monotonic(), process_time()
    model, report, *_ = train(binary, True)
    ensure(encoded(model) == MODEL.read_bytes(), "fitted expressions changed")
    ensure(encoded(report) == JOURNAL.read_bytes(), "counterfactual measurements changed")
    print("Training seconds, elapsed and parent process", round(monotonic()-start, 3),
          round(process_time()-cpu, 3))
    print("Model", len(encoded(model)), sha256(encoded(model)).hexdigest())


if __name__ == "__main__":
    verify(str(Path(sys.argv[1]).resolve()))
