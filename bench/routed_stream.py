"""Controlled retraining of the teacher and its students on short signed courses.

The only persistent state of retain() is a learned mask and eight weights.
The experiment separately computes reference trajectories with full replay.
The archive records each distinct transition and its actual updates.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import SUBSETS, require, weights
from bench.routed_student import train
from bench.routed_train import discover, pack, pool, trial

REPRESENTATIVES = ((1,2,2), (1,3,3), (3,2,2), (4,1,1), (3,1,1))
CORE = ((3,1,1), (2,1,4), (2,4,1))
DEST = Path("results/routed/stream.zlib")


def empty():
    return dict(mask=0, weights=[0]*8, subsets=list(SUBSETS))


def step(model, current, previous=(), guard=False):
    """Fit current plus optional replay. A guard first tests current only."""
    w = weights(model)
    if guard:
        def score(x):
            return sum(c for j, c in enumerate(w) if x & (1 << j))
        if all(score(x) > score(y) for x, y in current):
            return model, []
    return discover(sorted(set(current).union(previous)), w)


def retain(model, magnitudes):
    """Apply one guarded update to a solvable positive integer triple."""
    v = tuple(magnitudes)
    require(len(v) == 3 and all(type(x) is int and x > 0 for x in v), "expected three magnitudes")
    current = pool([trial(v)])
    require(current, "ambiguous source")
    return step(model, current, guard=True)[0]


def census():
    tasks = [trial(v) for v in REPRESENTATIVES]
    edges = [pool([t]) for t in tasks]
    # A fresh reference fit for every set of seen tasks.
    cold = [[empty(), []]]
    support = [[]]
    for subset in range(1, 32):
        rows = pool([t for i, t in enumerate(tasks) if subset & (1 << i)])
        support.append(rows)
        cold.append(step(empty(), rows))
    states = []
    for p, _ in cold:
        if p not in states:
            states.append(p)

    def index(run):
        p, log = run
        return states.index(p), log

    local = [[index(step(state, e)) for e in edges] for state in states]
    guarded = [[index(step(state, e, guard=True)) for e in edges] for state in states]
    replay = [[index(step(model, e, history)) for e in edges]
              for (model, _), history in zip(cold, support, strict=True)]
    students = [train(p) for p in states]

    # The same initial weights can come from unequal sets of facts.
    ambiguity = []
    for values in ((1,2,2), (1,2,4)):
        task = trial(values)
        initial, search = step(empty(), pool([task]))
        replayed = step(initial, edges[-1], pool([task]))
        kept = step(initial, edges[-1], guard=True)
        ambiguity.append([task, initial, search, replayed, kept])

    short = []
    for course in (CORE, (*CORE, (4,2,1))):
        records = [trial(v) for v in course]
        short.append([records, *step(empty(), pool(records))])
    return dict(tasks=tasks, states=states, cold=list(map(index, cold)),
                guarded=guarded, local=local, replay=replay, students=students,
                ambiguity=ambiguity, short=short)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not DEST.exists(), "existing transition history")
    record = census()
    data = pack(record)
    if args.record:
        with DEST.open("xb") as dest:
            dest.write(zlib.compress(data, 9))
    require(zlib.decompress(DEST.read_bytes()) == data, "changed transitions")
    print("Teacher states", [p["weights"] for p in record["states"]])
    print("Raw bytes", len(data), "compressed", DEST.stat().st_size, "digest", sha256(data).hexdigest())
