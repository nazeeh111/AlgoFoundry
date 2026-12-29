"""Bind the paper's tables to the experiments, with an offline panel replay.

No new draw is recorded. The supplementary archive includes a frozen
registration and complete first-attempt journal. Repository history is
checked separately by tools/check-response-panel.sh in a full checkout.
"""
from argparse import ArgumentParser
from csv import DictReader
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench import response_panel as experiment
from tools import response_lock as lock
from tools import response_report as report
from verification import response_panel as independent
from verification import routed as arithmetic
from verification import routed_stream as retention

PLAN = "5040929c354093c0a98b852b6dcc2f77d178df34"
RECEIPT = "7ccacc3a72e2aac2daf7087ca5279b4224b35f604b1972e4493daf566790200e"
DECODER = "cc40f70da87f4c078ec9993cb1b29be02d1d79eb3e6748c66da44d9626a5152b"
DATA = Path("results/routed")
CHECKPOINTS = {
    "initial": "Untrained", "two": "Through 2", "three": "Through 3", "final": "Through 4",
    "final_alone": "Last block alone", "no_replay": "Warm, last only",
    "pooled": "Pooled from zero", "dense": "Eight features",
}
TEACHERS = {
    "initial": "Zero teacher", "two": "First teacher", "three": "Second teacher",
    "quiet": "Silence last", "inverted": "Negated second", "warm": "Warm start",
    "replay": "Replay from zero",
}
POLICIES = {
    "paths_alone": "Paths only", "paths": "Second", "no_time": "No time", "shift": "Shift",
    "final": "Final", "pooled": "Pooled", "reverse": "Reverse", "hybrid": "Hybrid",
    "products_alone": "Products only", "forecast": "Forecast", "adaptive": "Adaptive",
    "counts": "First", "counts_alone": "Counts only", "no_shift": "No shift",
    "neural": "Network", "floor": "Bound", "strict_floor": "Strict bound", "initial": "Untrained",
    "retrieve": "Retrieval", "permuted": "Permuted", "period": "Period", "shuffle": "Shuffle",
}


def check(ok, detail):
    if not ok:
        raise ArithmeticError(detail)


def registration():
    """Check the original manifest and the sealed data before replaying any case."""
    blob = lock.RECEIPT.read_bytes()
    check(sha256(blob).hexdigest() == RECEIPT, "changed protocol receipt")
    check(lock.SEED.read_bytes() == (PLAN+"\n").encode(), "changed draw seed")
    manifest = json.loads(blob)
    check(manifest["revision"] == manifest["remote"] == PLAN, "registration mismatch")
    files = manifest["files"]
    check(set(files) == {str(lock.INPUTS), *lock.INPUTS.read_text().splitlines()}, "roster mismatch")
    for name, expected in files.items():
        p = Path(name)
        check(p.resolve() == Path.cwd()/p and sha256(p.read_bytes()).hexdigest() == expected, name)
    return experiment.existing(PLAN)


def panel(blob):
    """Replay the frozen producer and a second implementation on all 384 settings."""
    actual, _ = experiment.evaluate(PLAN)
    check(lock.canonical(actual) == blob, "different program or choice on replay")
    trained = independent.weights()
    programs = purchases = runs = cases = 0
    for (spec, variants), (expected, matrix) in zip(actual, independent.roster(PLAN), strict=True):
        check(spec == expected and spec[3] == 0, "input generation")
        caps = [59, 97] if spec[1] >= 61 else [59]
        for row, cap in zip(variants, caps, strict=True):
            programs += independent.verify_trial(matrix, cap, trained, row)
            runs += len(independent.RULES)
            purchases += sum(len(d)+len(c) for d, c, _ in row[-1].values())
        cases += 1
        if cases % 64 == 0:
            print("independent reconstruction", cases, "instruments", flush=True)
    check((cases, runs, purchases, programs) == (256, 8448, 217007, 579), "panel totals")
    print("Verified both implementations on 8,448 runs and 217,007 purchases")


def source():
    tex = Path("paper/routed/routed.tex")
    if not tex.exists() and Path.cwd().name == "anc":
        tex = Path("../routed.tex")
    return tex.read_text(encoding="utf-8")


def table(tex, name, rows):
    begin = r"\label{thm:stream}" if name == "states" else r"\tab{"+name+"}"
    check(tex.count(begin) == 1, "missing table "+name)
    body = tex.split(begin)[1].split(r"\end{tabular}")[0]
    entries = body.split(r"\midrule", 1)[1].split(r"\bottomrule")[0]
    actual = []
    for line in entries.splitlines():
        line = line.strip()
        if not line or line == r"\midrule":
            continue
        check(line.endswith(r"\\"), ("unexpected table content", name, line))
        actual.append(tuple(v.strip() for v in line[:-2].split("&")))
    expected = [tuple(map(str, row)) for row in rows]
    check(actual == expected, (name, "paper table differs", actual, expected))


def lessons(tex):
    projected = {(x & 31, y & 31) for x, y in arithmetic.universe()}
    witnesses = [
        ((3,1,1), "3-1-1", 1, 0, (20,1), "c+e-a"),
        ((2,1,4), "2+4", 6, 1, (0,12), "-c-d"),
        ((2,4,1), "2-1", 1, 4, (16,4), "e-c"),
        ((2,1,4), "2-1", 1, 4, (12,16), "c+d-e"),
        ((3,1,1), "3", 3, 2, (2,8), "b-d"),
    ]
    rows = []
    for (values, expression, left, right, pair, text), direction in zip(
            witnesses, arithmetic.FACETS, strict=True):
        book = arithmetic.symbols(values)
        check(any(left in book[i] and right in book[j] for i, j, _ in arithmetic.LEFT), values)
        codes = tuple(sum(1 << i for i, letters in enumerate(book[:5]) if value in letters)
                      for value in (left, right))
        check(codes == pair, "witness signature")
        matches = {e for e in projected if arithmetic.difference(*e, 31)[:5] == direction}
        check(matches == {pair}, ("nonunique direction", matches))
        show = lambda item: "$"+str(item).replace(" ", "")+"$"
        rival = "1+1" if pair == (2,8) else str(right)
        rows.append((show(values), show(expression)+r" vs.\ "+show(rival), show(pair), show(text)))
    table(tex, "lessons", rows)
    # A single task forces at least five levels.
    book = arithmetic.symbols((4,2,1))
    check(all(any(x in book[i] and x-1 in book[j] for i, j, _ in arithmetic.LEFT)
              for x in range(1, 5)), "chain witnesses")
    check(not any(all(book[i] & book[j] for i, j in zip(a, b, strict=True))
                  for a, b in product(arithmetic.LEFT, arithmetic.RIGHT)), "ambiguous chain")


def training(tex):
    data = arithmetic.archive()
    audit = json.loads((DATA/"audit.json").read_bytes())
    w = Path("model/routed.json").read_bytes()
    check(len(w) == 96 and sha256(w).hexdigest() == DECODER and DECODER in tex, "deployed model")
    check(data["policies"]["final"] == json.loads(w), "different export")
    check(data["policies"]["final"]["weights"] == [-6,3,-3,2,-2,0,0,0], "learned coefficients")
    rows = []
    for key, name in CHECKPOINTS.items():
        trials = data["search"].get(key, {}).get("rounds", [])
        updates = sum(len(r[2]) for r in trials if r[1] != "cycle")
        universal, seen, _ = audit["checks"][key]
        rows.append((name, data["policies"][key]["mask"], len(trials), updates, seen, universal))
    table(tex, "training", rows)
    controls = json.loads((DATA/"transfer.json").read_bytes())["runs"]
    rows = []
    for key, name in TEACHERS.items():
        run = controls[key]
        if key in ("replay", "warm"):
            label = "Archive" if key == "replay" else "None"
        else:
            hint = run["hint"]
            label = "$%d>%d$" % tuple(hint) if hint else "Tie"
        rows.append((name, label, len(run["updates"]), run["margin_evaluations"], len(run["failures"])))
    table(tex, "advice", rows)
    changes = json.loads((DATA/"interventions.json").read_bytes())
    check(len(changes["single_replay"]) == 5 and len(changes["remove_one"]) == 22, "refits")
    check([e[0] for e in changes["omissions"]] == [[148,65]], "edge interventions")
    check(audit["drift"] == ["221", "223", "245", "247"], "changed nonlinear heights")
    check(audit["minimum"] == [31,47,55,59,93,117,174,186], "smallest projections")
    check([r["failures"] for r in changes["tables"] if r["mask"] == 31] == [16,0], "tree control")


def outcomes(tex, blob):
    csv, paired = report.evaluate(json.loads(blob))
    check(csv == (lock.ROOT/"comparison.csv").read_bytes(), "panel CSV")
    check(paired == (lock.ROOT/"decisions.json").read_bytes(), "paired results")
    report_data = json.loads(paired)
    check(len(report_data["flags"]) == 9 and not any(report_data["flags"].values()), "decision flags")
    fixed = {r["method"]: r for r in DictReader(csv.decode().splitlines()) if r["stratum"] == "fixed"}
    check(set(fixed) == set(POLICIES), "policy names")
    rows = []
    for key in sorted(fixed, key=lambda k: int(fixed[k]["after_one"])):
        row = fixed[key]
        check(row["paid_one"] == "214" and row["improvable"] == "51", "changed information budget")
        pair = report_data["pairs"]["fixed"].get(key)
        score = " / ".join(map(str, pair["after_one"])) if pair else "---"
        rows.append((POLICIES[key], *[row[f] for f in ("after_one", "after_four", "first_hits",
                                                       "four_hits", "paid_four", "proof_cost")], score))
    table(tex, "panel", rows)


def applications(tex):
    study = json.loads((DATA/"filters.json").read_bytes())
    cases = study["improved"]
    check(len(cases) == 78 and len({r[0] for r in cases}) == 12, "post hoc coverage")
    rows = [(name.replace("-", " ").title(), time, p, len(taps), len(taps)-1)
            for name, method, time, p, _, taps in cases if method == "final"]
    table(tex, "repaired", rows)
    physical = json.loads((DATA/"physical.json").read_bytes())
    check((len(physical["systems"]), physical["placements"], physical["trajectories"],
           physical["normalized_alternatives"]) == (41, 70848, 164, 469472), "physical checks")
    for name, n, hits, control in (("replay", 22, 8, "three"), ("weighted", 19, 2, "no_replay")):
        systems = study[name]
        check(len(systems) == n and sum(bool(s["learned"]) for s in systems) == hits, name)
        check(all({control, "final", "pooled"} <= set(s["certified"]) for s in systems), name)
    timings = json.loads((DATA/"prepared-cost.json").read_bytes())
    check(timings["settings"] == dict(repeats=9, preparations=64, application_groups=256), "run shape")
    rows = []
    for case, samples in timings["cases"]:
        methods = ("two", "graph", "three", "five")
        setup = [f"{median(samples[k][0])/64000:.3f}" for k in methods]
        use = [f"{median(samples[k][1])/1024000:.3f}" for k in methods]
        if not rows:
            check(all(v in tex for v in setup), "setup medians")
        rows.append((2*case["p"], case["channels"], *use))
    table(tex, "cost", rows)


def streams(tex):
    data = retention.load()
    retention.closure(data)
    ratios = ("Empty history", "$1/2$", "$3/2$ or ordinary", "$4$", "$3$")
    table(tex, "states", [
        (i, ratios[i], model["mask"], "$("+",".join(map(str,model["weights"]))+")$")
        for i,model in enumerate(data["states"])])
    totals = retention.students(data)
    labels = {"local": "Latest task only", "replay": "Replay each step",
              "guarded": "Guard, latest task", "guarded_replay": "Guard, replay"}
    table(tex, "streams", [(label, *totals[key]) for key,label in labels.items()])
    witnesses, work = retention.boundary(data)
    table(tex, "obstruction", [(m, "$"+",".join(map(str,seq)).replace(" ","")+"$")
                               for m,seq in witnesses.items()])
    table(tex, "work", work)


def verify_tables(tex, blob):
    check(tex.count(r"\begin{tabular}") == tex.count(r"\end{tabular}") == 10, "table count")
    lessons(tex)
    training(tex)
    streams(tex)
    outcomes(tex, blob)
    applications(tex)
    cited = {key for group in re.findall(r"\\cite\{([^{}]*)\}", tex) for key in group.split(",")}
    items = re.findall(r"\\bibitem\{([^{}]*)\}", tex)
    check(cited == set(items) and len(cited) == len(items), "unused, missing or duplicate citations")
    print("Verified ten manuscript tables, comparison witnesses, controls and", len(items), "citation keys")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--panel", action="store_true", help="also replay the frozen producer and verifier")
    args = parser.parse_args()
    data = registration()
    verify_tables(source(), data)
    if args.panel:
        panel(data)
