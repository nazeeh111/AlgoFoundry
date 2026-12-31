"""Online counter updates and development checks on previously public tasks."""
from hashlib import sha256
from pathlib import Path
from time import process_time_ns
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_balance import bits, dot, IDS
from algofoundry.quiet_field import MODEL, Planner, Policy, STAGES, Weights, load
from algofoundry.quiet_guard import CODES
from algofoundry.routed import require
from bench.quiet_fit import source
from bench.quiet_game import ALL, INDEX, passes
from bench.quiet_targets import FAMILIES
from bench.routed_train import pack

STORY = Path("results/routed/field-fit.zlib")
DEV = Path("results/routed/field-dev.json")
CODE = {d: k for k, d in enumerate(CODES)}


def curriculum():
    """The earlier 42 are development data. Use the registered inclusion rule."""
    yield [(n*10000+i, tuple(CODE[d] for d in ds)) for n, block in source() for i, ds in block]
    old = json.loads(Path("results/quiet/exposed.json").read_bytes())
    seen = {frozenset(v) for group in old.values() for v in group}
    cases = {f: [] for f in FAMILIES}
    for i, raw in enumerate(Path("results/quiet/attempt.jsonl").read_bytes().splitlines()[1:], 1):
        row = json.loads(raw)
        ds = frozenset(row["feedback"])
        if ds not in seen and row["solutions"]:
            cases[row["book"]["key"][0]].append((i, tuple(row["feedback"])))
        seen.add(ds)
    yield from cases.values()


def train():
    require(IDS == INDEX, "program indexing")
    data, updates, counts = list(curriculum()), [], []
    for block in data:
        scores = [0]*len(IDS)
        changes = []
        for addr, ds in block:
            mask = ALL
            for r in ds:
                mask &= passes(CODES[r])
            for j in bits(mask):
                scores[j] += 1
            changes.append([addr, format(mask, "x")])
        counts.append(tuple(scores))
        updates.append(changes)
    sizes = tuple(map(len, data))
    require(sizes == (254, 5, 11, 7, 19), "training sources changed")
    return Weights(sizes, tuple(counts)), updates


def development(model):
    """Rebuild the pre-test family deletion experiment. No fresh generator import."""
    planner = Planner()
    blocks = list(curriculum())
    out = {}
    for i, family in enumerate(FAMILIES, 1):
        sub = Weights(model.sizes[:i]+model.sizes[i+1:], model.counts[:i]+model.counts[i+1:])
        total = {}
        for key in ("plain", "signed", "field", "pooled", "symbolic", "clean_pool"):
            plan = sub.rank(key) if key != "clean_pool" else sorted(
                range(len(IDS)), key=lambda j: -sum(a[j] for a in sub.counts[1:]))
            p = Policy(plan, planner)
            calls = 0
            for _, ds in blocks[i]:
                answer = p.search(lambda w: next((CODES[r] for r in ds if dot(w, CODES[r]) <= 0), None))
                require(answer.solved, "missed development case")
                calls += len(answer.history)
            total[key] = calls
        out[family] = total
    return dict(folds=out, opening={k: IDS[next(i for i in model.rank(k)
                if planner.shortest((1 << 75)-1)[1] >> i & 1)] for k in STAGES})


def raw(model):
    return pack(dict(sizes=model.sizes, counts=model.counts))


if __name__ == "__main__":
    start = process_time_ns()
    model, story = train()
    elapsed = process_time_ns()-start
    print("Private-compatible rankings", len(IDS), "fit process ns", elapsed)
    print("Weights digest", sha256(raw(model)).hexdigest(), "bytes", len(raw(model)))
    require(load() == model and zlib.decompress(STORY.read_bytes()) == pack(story), "fit changed")
    dev = development(model)
    require(pack(dev) == DEV.read_bytes(), "development changed")
    print("Development", dev)
