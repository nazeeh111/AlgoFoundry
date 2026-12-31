"""Audit the public draw or record it once, only after its registration."""
from collections import Counter
from pathlib import Path
import json
import os
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_guard import CODES
from algofoundry.quiet_rank import valid
from algofoundry.routed import require
from bench.quiet_targets import directions
from bench.routed_train import pack
from bench.field_solvers import NAMES, BUDGET, resources, trial
from bench.field_fit import CODE
from bench.field_sensors import FAMILIES, roster, priority, generate
from tools import field_lock as lock


def episode(seed, key, seq, state):
    book = generate(seed, key)
    ordered = priority(seed, key, directions(book))
    return dict(key=key, enabled=book["enabled"], aliases=len(book["groups"]),
                digest=lock.digest(pack(book)), ordered=[CODE[d] for d in ordered],
                solutions=valid(ordered).bit_count(),
                rounds=[trial(order, state, 2*seq+k)
                        for k, order in enumerate((ordered, ordered[::-1]))])


def cost(result):
    status, path = result
    return len(path) if status == "solved" else 9


def aggregate(rows):
    inventory = json.loads(zlib.decompress(lock.EXPOSED.read_bytes()))
    return endpoints(rows, inventory)


def endpoints(rows, inventory):
    fixed = frozenset(CODE[d] for d in directions(dict(key=("", 4, 0), groups=[])))
    previous = {frozenset(ds) | fixed for section in inventory.values() for ds in section}
    previous_hits = {valid(CODES[d] for d in ds) for ds in previous}
    old = frozenset.union(*previous)
    remaining = set(previous)
    known_hits = set(previous_hits)
    primary, strict, fresh, unseen_bad = [], [], [], []
    unique, known = set(), set()
    for i, row in enumerate(rows):
        target = frozenset(row["ordered"])
        require(fixed <= target, "missing private comparisons")
        unique.add(target)
        if target in previous:
            known.add(target)
        if target in remaining:
            continue
        remaining.add(target)
        if not row["solutions"]:
            unseen_bad.append(i)
            continue
        primary.append(i)
        hits = valid(CODES[d] for d in target)
        if hits not in known_hits:
            strict.append(i)
        known_hits.add(hits)
        if target-old:
            fresh.append(i)
    cohorts = dict(primary=primary, new_solutions=strict, new_difference=fresh,
                   feasible=[i for i, row in enumerate(rows) if row["solutions"]],
                   infeasible=unseen_bad, all=list(range(len(rows))))
    for name in FAMILIES:
        cohorts[name] = [i for i in primary if rows[i]["key"][0] == name]

    def tabulate(k, indices):
        runs = [rows[i]["rounds"][k]["runs"] for i in indices]
        target = [cost(v[NAMES.index("field")]) for v in runs]
        result = {}
        for j, tag in enumerate(NAMES):
            data = [v[j] for v in runs]
            prices = [cost(v) for v in data]
            calls = [len(p) for _, p in data]
            changes = [b-a for a, b in zip(target, prices, strict=True)]
            result[tag] = [sum(prices), prices.count(1), sum(c < 9 for c in prices),
                           sum(calls), max(calls, default=0), sum(s == "refuted" for s, _ in data),
                           sum(v > 0 for v in changes), sum(v < 0 for v in changes)]
        return result

    chosen = {k: len(v) for k, v in cohorts.items()}
    results = [{k: tabulate(i, v) for k, v in cohorts.items()} for i in range(2)]

    def tests(report):
        totals = {key: row[0] for key, row in report["primary"].items()}
        stricter = {key: row[0] for key, row in report["new_solutions"].items()}
        return dict(coverage=all(chosen[k] for k in FAMILIES),
                    progressive=totals["plain"] > totals["signed"] > totals["pair"] > totals["field"],
                    leader=all(totals["field"] < v for k, v in totals.items() if k != "field"),
                    novel=bool(strict) and all(stricter["field"] < stricter[k]
                                               for k in ("plain", "signed", "pair", "latest")))

    checks = [tests(r) for r in results]
    times = {tag: sum(episode["ns"][j] for row in rows for episode in row["rounds"])
             for j, tag in enumerate(NAMES)}
    return dict(sizes=chosen, unique=len(unique), known=len(known),
                channels=sorted(Counter(sum(r["enabled"]) for r in rows).items()),
                exposed=len(previous), exposed_labels=len(previous_hits-{0}),
                primary=primary, strict=strict, checks=checks,
                passed=all(all(t.values()) for t in checks), results=results, ns=times)


def check_row(original, actual):
    for a, b in zip(original["rounds"], actual["rounds"], strict=True):
        require(len(a["ns"]) == len(NAMES) and
                all(type(t) is int and t >= 0 for t in a["ns"]), "invalid timing")
        b["ns"] = a["ns"]
    require(pack(original) == pack(actual), "different instrument, order or trial")


def append(data):
    with lock.LOCAL.open("ab") as f:
        f.write(pack(data))
        f.flush()
        os.fsync(f.fileno())


def load_record():
    dec = zlib.decompressobj()
    b = dec.decompress(lock.RECORD.read_bytes(), 8000000)
    require(dec.eof and not dec.unconsumed_tail and not dec.unused_data, "journal framing")
    data = json.loads(b)
    require(pack(data) == b, "noncanonical observation")
    return data


def execute(mode):
    writing = mode in ("--record", "--resume")
    if writing:
        seed, _ = lock.history(True)
        require(lock.LOCAL.is_file() == (mode == "--resume"), "unexpected local journal")
    else:
        seed = lock.offline()
    state, inventory, times = resources()
    header = dict(seed=seed, methods=NAMES, cap=BUDGET, subjects=len(roster()),
                  sizes=inventory, setup_ns=times)
    if writing:
        if mode == "--record":
            lock.LOCAL.parent.mkdir(parents=True, exist_ok=True)
            with lock.LOCAL.open("xb") as first:
                first.write(pack(header))
                first.flush()
                os.fsync(first.fileno())
        stored = []
        for line in lock.LOCAL.read_bytes().splitlines(keepends=True):
            value = json.loads(line)
            require(pack(value) == line, "partial or noncanonical row")
            stored.append(value)
    else:
        stored = load_record()
    h, *rows = stored
    require(len(h["setup_ns"]) == 3 and all(type(v) is int and v >= 0 for v in h["setup_ns"])
            and pack(h) == pack(dict(header, setup_ns=h["setup_ns"])), "protocol change")
    require(len(rows) <= len(roster()) and (writing or len(rows) == len(roster())), "incomplete")
    for i, key in enumerate(roster()):
        data = episode(seed, key, i, state)
        if i < len(rows):
            check_row(rows[i], data)
        else:
            require(writing and i == len(rows), "missing measurement")
            append(data)
            rows.append(data)
        if (i+1) % 24 == 0:
            print("Completed", i+1, "instruments")
    totals = aggregate(rows)
    if writing:
        lock.history(True)
        require(lock.LOCAL.read_bytes() == b"".join(pack(r) for r in [h, *rows]),
                "changed experiment record")
        with lock.RECORD.open("xb") as f:
            f.write(zlib.compress(pack([h, *rows]), 9))
        with lock.SUMMARY.open("xb") as f:
            f.write(pack(totals))
        require(pack(load_record()) == pack([h, *rows]), "readback failure")
    require(pack(totals) == lock.SUMMARY.read_bytes(), "different summary")
    print("Counts", totals["sizes"])
    print("Pass", totals["passed"], totals["checks"])
    for report in totals["results"]:
        print("Primary", sorted((v[0], k) for k, v in report["primary"].items()))


if __name__ == "__main__":
    require(sys.argv[1:] in ([], ["--record"], ["--resume"]), "unexpected arguments")
    execute(sys.argv[1] if sys.argv[1:] else "")
