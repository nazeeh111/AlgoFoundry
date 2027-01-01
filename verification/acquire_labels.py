"""Rebuild the active weights and audit each measurement of the labeling procedure."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.acquire import Audit, DIGEST, MODEL
from verification.field_moves import IDS, BIT, data
from verification.quiet_balance import members, NAMES
from verification.quiet_game import DELTA, check, load, solutions
from verification.quiet_prior import ACTIONS, positive
from verification.routed_quiet import pack

WEIGHTS = Path("model/quiet-active.zlib")
LOG = Path("results/routed/acquire-trace.zlib")
REPORT = Path("results/routed/acquire-use.json")


def baseline(ds, truth):
    """Recompute a negative-only sweep by direct scans."""
    surviving, hits, count = set(IDS), set(), 0
    for j in IDS:
        if j not in surviving:
            continue
        count += 1
        failure = next((d for d in ds if not positive(ACTIONS[j], DELTA[d])), None)
        if failure is None:
            surviving.remove(j)
            hits.add(j)
        else:
            surviving = {v for v in surviving if positive(ACTIONS[v], DELTA[failure])}
    check(not surviving and hits == truth, "baseline coverage")
    return count


def check_steps(audit):
    catalog = {j: i for i, j in enumerate(audit.names)}
    check(len(IDS) == 644 and set(IDS) == set(NAMES), "candidate coverage")

    @lru_cache(maxsize=8192)
    def action(rows, cols, b):
        return audit.representative(rows, cols, b)

    def check_trace(ds, trail):
        check(1 <= len(trail) <= 16, "acquisition cost")
        actual = solutions(ds)
        check(actual == sum(BIT[j] for j in IDS if all(
              positive(ACTIONS[j], DELTA[d]) for d in ds)), "complete sweep disagreement")
        truth = {NAMES[i] for i in members(actual)}
        accepted, rejected = set(), set()
        rows, cols = audit.full, audit.cols
        for k, (j, reply) in enumerate(trail):
            rows, cols = audit.clean(rows, cols)
            check(rows and j in catalog and catalog[j] == action(rows, cols, 16-k), "wrong experiment")
            outcome = next((d for d in ds if not positive(ACTIONS[j], DELTA[d])), None)
            check(outcome == reply, "wrong single answer")
            if outcome is None:
                accepted.add(j)
                cols &= audit.allow[catalog[j]]
            else:
                rejected.add(outcome)
                needed = rows & audit.support.get(outcome, 0)
                if not needed:
                    rows = 0
                else:
                    covers = {rows & audit.support[r] for r in members(cols & audit.fail[catalog[j]])}
                    # Largest containing child, then the lowest integer.
                    rows = min((s for s in covers if needed & s == needed),
                               key=lambda s: (-s.bit_count(), s))
        check(not audit.clean(rows, cols)[0], "incomplete collection")

        # Independent derivation of the solution set. Keep all individual
        # replies, with no projection or enlargement to worst-case children.
        # With no positive answer, no solution can remain consistent.
        possible = {i for i, env in enumerate(audit.allow)
                    if all(env >> d & 1 for d in rejected)}
        if accepted:
            candidates = audit.cols
            for j in accepted:
                candidates &= audit.allow[catalog[j]]
            fixed = set()
            while True:
                implied = {i for i in possible if not candidates & audit.fail[i]}
                if not implied-fixed:
                    break
                for i in implied-fixed:
                    candidates &= audit.allow[i]
                fixed |= implied
            check(fixed == possible, "ambiguous acquired labels")
        else:
            check(not possible, "missing first acceptance")
        recovered = {j for i in possible for j in audit.clusters[i]}
        check(recovered == truth, "wrong learned labels")
        return recovered, baseline(ds, truth)

    return check_trace


def summarize(measurements):
    calls = Counter(len(row) for row, _, _ in measurements)
    return dict(tasks=len(measurements), naive=644*len(measurements),
                one_sided=sum(n for _, n, _ in measurements),
                total=sum(k*v for k, v in calls.items()), worst=max(calls),
                distribution=sorted(calls.items()), total_hits=sum(n for _, _, n in measurements),
                acceptances=sum(d is None for path, _, _ in measurements for _, d in path))


def verify():
    payload = json.loads(zlib.decompress(LOG.read_bytes()))
    collect = check_steps(Audit(load(MODEL, DIGEST)))
    trained, counts, snapshots = [], Counter(), []
    blocks = data()
    order = (4, 1, 2, 3)
    names = ("bucket", "drop", "exchange", "triangle")
    for k, label, stage in zip(order, names, payload["training"], strict=True):
        check(stage["group"] == label, "unrecognized family")
        for (idx, ds), (addr, trail, expected) in zip(blocks[k], stage["episodes"], strict=True):
            hits, one = collect(ds, trail)
            check(idx == addr and int(expected, 16) == sum(1 << i for i, j in enumerate(IDS)
                                                         if j in hits), "label order")
            counts.update(hits)
            trained.append((trail, one, len(hits)))
        raw = pack(dict(tasks=len(trained), counts=[counts[i] for i in IDS]))
        check(sha256(raw).hexdigest() == stage["weights"], "history drift")
        if label == "exchange":
            check(zlib.decompress(WEIGHTS.read_bytes()) == raw and len(trained) == 35,
                  "released checkpoint")
        snapshots.append(summarize(trained))
    _, *records = json.loads(zlib.decompress(Path("results/field/observations.zlib").read_bytes()))
    audit = []
    for rev, traces in zip((False, True), payload["probes"], strict=True):
        block = []
        for row, path in zip(records, traces, strict=True):
            ds = row["ordered"]
            hits, one = collect(ds[::-1] if rev else ds, path)
            check(len(hits) == row["solutions"], "changed labels")
            block.append((path, one, len(hits)))
        audit.append(summarize(block))
    check(pack(dict(development=snapshots[-2:], panel=audit)) == REPORT.read_bytes(),
          "wrong aggregate")
    print("Cumulative paid calls", [x["total"] for x in snapshots])
    print("Full panel checks", [x["total"] for x in audit])


if __name__ == "__main__":
    verify()
