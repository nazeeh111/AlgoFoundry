"""Recreate every sensor, weight update, decision and endpoint without the trial code."""
from collections import Counter
from itertools import product
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.field_moves import ControllerAudit, NAMES, OLD
from verification.field_sensor import FAMILIES, DICTIONARY, inspect, replay_arrays
from verification.quiet_game import DELTA, check, solutions
from verification.quiet_panel import orders, trace
from verification.quiet_prior import ACTIONS, lessons, positive
from verification.quiet_panel import satisfying
from verification.routed_quiet import pack, read

ROOT = Path("results/field")


class Auditor:
    def __init__(self, header):
        check(tuple(header["methods"]) == NAMES and header["cap"] == 8, "different study")
        self.solver = ControllerAudit()
        self.solver.validate(header["sizes"]["reachable"])
        self.ranks = orders()
        training = {ds for stage in lessons(read()[1]) for _, ds in stage}
        self.memory = [(frozenset(ds), satisfying(ds)) for ds in training]
        self.seed = header["seed"]
        self.arrays = 0
        self.calls = 0
        self.unique = set()

    def row(self, key, row):
        labels, arrays, hit = inspect(self.seed, key, row)
        if hit:
            self.arrays += replay_arrays(labels, arrays, ACTIONS[(hit & -hit).bit_length()-1])
        self.unique.add(hit)
        used = set()
        for record, ds in zip(row["rounds"], [row["ordered"], row["ordered"][::-1]], strict=True):
            check(len(record["ns"]) == len(NAMES) and all(type(n) is int and n >= 0
                  for n in record["ns"]), "timing coverage")
            for tag, result in zip(NAMES, record["runs"], strict=True):
                status, path = result
                check(1 <= len(path) <= 8, "missing or excess payment")
                self.calls += len(path)
                for k, (j, d) in enumerate(path):
                    check(type(j) is int and 0 <= j < len(ACTIONS), "outside program library")
                    actual = next((r for r in ds if not positive(ACTIONS[j], DELTA[r])), None)
                    check(actual == d and (d is not None or k+1 == len(path)), "false feedback")
                if status == "solved":
                    j = path[-1][0]
                    check(hit >> j & 1 and path[-1][1] is None, "invalid algorithm")
                    if j not in used:
                        replay_arrays(labels, arrays, ACTIONS[j])
                        used.add(j)
                if status == "refuted":
                    check(not hit, "false refutation")
                if tag in OLD:
                    trace(tag, result, ds, self.ranks, self.memory)
                else:
                    self.solver.check_run(tag, path, status)
            if hit:
                for name in ("uniform", "late"):
                    calls = [len(record["runs"][NAMES.index(n)][1]) for n in (name, "guard_"+name)]
                    check(-1 <= calls[0]-calls[1] <= 4, "violated guard")
        return hit


def verify_counts(records, summary):
    exposed = json.loads(zlib.decompress((ROOT/"exposed.zlib").read_bytes()))
    audit_endpoints(records, summary, exposed)


def audit_endpoints(records, summary, exposed):
    # Apply the six inequalities even when a historical source lacked private symbols.
    unit = tuple(tuple(int(k == i) for k in range(6)) for i in range(6))
    mandatory = frozenset(DICTIONARY[tuple(x-y for x, y in zip(unit[a], unit[b], strict=True))]
                          for a in (0, 2, 4) for b in (1, 3, 5) if a+b <= 5)
    previous = {mandatory.union(r) for v in exposed.values() for r in v}
    former = {solutions(ds) for ds in previous} - {0}
    first, new_hits = {}, {}
    cohorts = {name: [] for name in [*FAMILIES, "primary", "new_solutions",
                                     "new_difference", "infeasible", "feasible", "all"]}
    all_codes = set().union(*previous)
    for i, row in enumerate(records):
        ds = frozenset(row["ordered"])
        check(ds >= mandatory, "missing mandatory comparison")
        first.setdefault(ds, i)
        cohorts["all"].append(i)
        if row["solutions"]:
            cohorts["feasible"].append(i)
    for ds, i in first.items():
        if ds in previous:
            continue
        mask = solutions(ds)
        if not mask:
            cohorts["infeasible"].append(i)
            continue
        cohorts["primary"].append(i)
        cohorts[records[i]["key"][0]].append(i)
        if ds - all_codes:
            cohorts["new_difference"].append(i)
        if mask not in former:
            new_hits.setdefault(mask, i)
    cohorts["new_solutions"] = list(new_hits.values())
    check(cohorts["primary"] == summary["primary"] and cohorts["new_solutions"] == summary["strict"],
          "selection discrepancy")
    check({k: len(v) for k, v in cohorts.items()} == summary["sizes"], "counts changed")
    check((len(first), len(first.keys() & previous), len(previous), len(former)) ==
          tuple(summary[k] for k in ["unique", "known", "exposed", "exposed_labels"]), "novelty")
    check(pack(summary["channels"]) == pack(sorted(Counter(r["enabled"].count(True)
          for r in records).items())), "sensor selection")

    def outcome(i, mode, tag):
        return records[i]["rounds"][mode]["runs"][NAMES.index(tag)]

    def loss(result):
        return len(result[1]) if result[0] == "solved" else 9

    passed = []
    for mode, report in enumerate(summary["results"]):
        check(report.keys() == cohorts.keys(), "wrong cohorts")
        for label, indices in cohorts.items():
            check(set(report[label]) == set(NAMES), "wrong methods")
            for name, actual in report[label].items():
                sample = [outcome(i, mode, name) for i in indices]
                calls = [len(v[1]) for v in sample]
                changes = [loss(r)-loss(outcome(i, mode, "field"))
                           for i, r in zip(indices, sample, strict=True)]
                expected = [sum(map(loss, sample)), sum(loss(x) == 1 for x in sample),
                            sum(r[0] == "solved" for r in sample), sum(calls), max(calls, default=0),
                            sum(r[0] == "refuted" for r in sample),
                            sum(delta > 0 for delta in changes), sum(delta < 0 for delta in changes)]
                check(expected == actual, ("wrong endpoint", label, name))
        costs = {k: v[0] for k, v in report["primary"].items()}
        adoption = [costs[k] for k in ("plain", "signed", "pair", "field")]
        strict = report["new_solutions"]
        flags = dict(coverage=all(bool(cohorts[k]) for k in FAMILIES),
                     progressive=all(a > b for a, b in zip(adoption, adoption[1:])),
                     leader=costs["field"] < min(v for k, v in costs.items() if k != "field"),
                     novel=bool(new_hits) and strict["field"][0] < min(
                         strict[k][0] for k in ("plain", "signed", "pair", "latest")))
        check(summary["checks"][mode] == flags, "decision")
        passed.append(all(flags.values()))
    check(len(passed) == 2 and summary["passed"] == all(passed), "overall decision")
    for i, tag in enumerate(NAMES):
        check(sum(r["ns"][i] for book in records for r in book["rounds"]) == summary["ns"][tag],
              "timing sum")


def verify():
    header, *records = json.loads(zlib.decompress((ROOT/"observations.zlib").read_bytes()))
    registration = json.loads((ROOT/"registration.json").read_bytes())
    check(header["seed"] == registration["plan"] == registration["seed"], "seed changed")
    check(header["subjects"] == len(records) == 288, "roster")
    auditor = Auditor(header)
    for key, row in zip(product(FAMILIES, (6, 8, 10), range(24)), records, strict=True):
        auditor.row(key, row)
    verify_counts(records, json.loads((ROOT/"totals.json").read_bytes()))
    print("Verified", auditor.calls, "submissions and", auditor.arrays,
          "comparison witnesses on feasible instruments")
    print("Distinct nonempty solution sets", len(auditor.unique-{0}))


if __name__ == "__main__":
    verify()
