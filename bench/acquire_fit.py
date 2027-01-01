"""Acquire every hit from the one-rejection oracle and update a cumulative model.

The supervised solution masks appear only in checks. No score, key, task
description, other label or set of differences reaches the collector.
"""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import process_time_ns
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_acquire import CODE, CODES, load as collector, system
from algofoundry.quiet_active import Experience, MODEL
from algofoundry.quiet_balance import IDS, FULL, PROGRAMS, dot
from algofoundry.routed import require
from bench.field_fit import curriculum
from bench.field_run import load_record
from bench.quiet_game import passes
from bench.routed_train import pack

TRACE = Path("results/routed/acquire-trace.zlib")
REPORT = Path("results/routed/acquire-use.json")
NAMES = {w: i for i, w in enumerate(PROGRAMS)}
ORDER = (4, 1, 2, 3)
FAMILIES = {1: "drop", 2: "exchange", 3: "triangle", 4: "bucket"}


def oracle(ds):
    """Construct the callback and the independent ledger of paid probes."""
    trail = []
    target = tuple(CODES[d] for d in ds)

    def query(w):
        failed = [d for d in target if dot(w, d) <= 0]
        d = failed[0] if failed else None
        trail.append([NAMES[w], None if d is None else CODE[d]])
        return d
    return query, trail


def probe(learner, ds):
    query, paid = oracle(ds)
    start = process_time_ns()
    result = learner.recover(query)
    elapsed = process_time_ns()-start
    require(paid == [[NAMES[w], None if d is None else CODE[d]] for w, d in result.history]
            and len(paid) <= 16, "unaccounted experiment")
    expected = FULL
    for d in ds:
        expected &= passes(CODES[d])
    require(expected == result.positives, "incorrect recovered hit vector")
    return result, paid, elapsed


def one_sided(ds):
    """Exact baseline. Skip every proposal contradicted by a returned reply."""
    query, paid = oracle(ds)
    mask, found = FULL, 0
    while mask:
        i = (mask & -mask).bit_length()-1
        d = query(PROGRAMS[IDS[i]])
        if d is not None:
            mask &= passes(d)
        else:
            found |= 1 << i
            mask ^= 1 << i
    return len(paid), found


def summary(rows):
    calls = [len(v[0]) for v in rows]
    return dict(tasks=len(rows), naive=len(rows)*len(IDS), one_sided=sum(v[1] for v in rows),
                total=sum(calls), worst=max(calls), distribution=sorted(Counter(calls).items()),
                acceptances=sum(d is None for v in rows for _, d in v[0]),
                total_hits=sum(v[2] for v in rows))


def fit(learner):
    groups = list(curriculum())
    state = Experience()
    blocks, trials, checkpoints, time_ns = [], [], [], 0
    for block in ORDER:
        history = []
        for address, ds in groups[block]:
            result, calls, elapsed = probe(learner, ds)
            state = state.update(result)
            time_ns += elapsed
            count, hits = one_sided(ds)
            require(hits == result.positives, "one-sided disagreement")
            trials.append((calls, count, hits.bit_count()))
            history.append([address, calls, format(hits, "x")])
        blocks.append(dict(group=FAMILIES[block], episodes=history,
                           weights=sha256(pack(asdict(state))).hexdigest()))
        checkpoints.append(state)
    return checkpoints, blocks, [summary(trials[:35]), summary(trials)], time_ns


def panel(learner):
    _, *books = load_record()
    groups, timing = [], 0
    for rev in (False, True):
        trials = []
        for book in books:
            ds = book["ordered"]
            if rev:
                ds = ds[::-1]
            result, calls, elapsed = probe(learner, ds)
            timing += elapsed
            count, labels = one_sided(ds)
            require(labels == result.positives and labels.bit_count() == book["solutions"],
                    "different panel solution set")
            trials.append((calls, count, labels.bit_count()))
        groups.append(trials)
    return groups, timing


def run():
    start = process_time_ns()
    learner = collector()
    system()
    preparation = process_time_ns()-start
    checkpoints, trace, development, elapsed = fit(learner)
    audits, spent = panel(learner)
    info = dict(development=development, panel=list(map(summary, audits)))
    raw = pack(dict(training=trace, probes=[[row[0] for row in group] for group in audits]))
    return pack(asdict(checkpoints[2])), raw, pack(info), [preparation, elapsed, spent]


if __name__ == "__main__":
    model, log, info, clock = run()
    require(zlib.decompress(MODEL.read_bytes()) == model, "different model")
    require(zlib.decompress(TRACE.read_bytes()) == log, "different acquisition trace")
    require(REPORT.read_bytes() == info, "different count")
    print("Weights", len(model), "bytes", sha256(model).hexdigest())
    print("Setup, 42 training episodes, 576 checks in process nanoseconds", clock)
    print(info.decode().strip())
