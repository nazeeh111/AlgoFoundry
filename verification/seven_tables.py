"""Check the article's eleven tables against the actual course and frozen trials."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import quiet_lock as lock
from verification.quiet_game import check, read, potential, PRIVATE, LIBRARY, DELTA
from verification.quiet_orders import DATA, EXPECTED, course, load, primaries
from verification.quiet_panel import NAMES, satisfying
from verification.quiet_prior import lessons, unpack, positive

PAPER = Path("paper/seven/seven.tex")
if not PAPER.is_file() and Path.cwd().name == "anc":
    PAPER = Path("../seven.tex")
NAMES_PRINTED = (
    "Initial", "Two", "Three", "Four", "Frequency", "Last", "Rotated", "Local distance",
    "Alternating distance", "Random", "Blind", "One-step minimax", "Minimax, frequency ties",
    "Retrieval", "Informed minimax",
)
LABEL = dict(zip(NAMES, NAMES_PRINTED, strict=True))
PINNED = {
    lock.REG: "87147233fa19e539e98cc5f20fc559d1a9ba4edc66f9e4e334c050eefe07a292",
    lock.JOURNAL: "907eafb5e74b44a426264c0b05dc6f54ad230303ab8e9e0a7df9ff45f38a5c4e",
    lock.SUMMARY: "4a802c627b76e0a057f285c0f465620a6111671dd3200632e3281b42a23345a5",
    Path("results/routed/game-deploy.json"):
        "6441ac0c3b3d6767e3f51845fd77ef2292232fe47f5489f0daae5b05fc473afa",
    Path("results/routed/seven-analysis.json"):
        "5c37e7b513172dc0fdf0e3bd94e373ce904650627fef42bf75fa41796e73c462",
}


def extract(tex):
    """Read only data rows in the small booktabs tables that have a caption."""
    found = {}
    for match in re.finditer(r"\\tab\{([a-z]+)\}", tex):
        key = match[1]
        check(key not in found, "duplicate table")
        body = tex[match.end():].split(r"\end{tabular}", 1)[0]
        rows = []
        check(r"\midrule" in body and r"\bottomrule" in body, "incomplete table")
        for raw in body.split(r"\midrule", 1)[1].splitlines():
            if raw.strip().endswith(r"\\"):
                rows.append([s.strip().strip("$") for s in raw.strip()[:-2].split("&")])
        found[key] = rows
    return found


def display(val):
    if type(val) is int:
        return f"{val:,}"
    return str(val)


def verify_tables(source, tables):
    observed = extract(source)
    check(set(observed) == set(tables), "unrecognized paper tables")
    for key, target in tables.items():
        expected = [[display(val) for val in row] for row in target]
        check(observed[key] == expected, "printed data differ in " + key)


def synthesis(upper):
    sets = {potential(w) for w in PRIVATE}
    maximal = [s for s in sets if not any(s < t for t in sets)]
    universe = [
        ("Primitive scoring programs", len(LIBRARY)),
        ("Pass all mandatory private comparisons", len(PRIVATE)),
        ("Distinct envelopes", len(sets)),
        ("Maximal envelopes", len(maximal)),
        ("Comparisons in maximal envelopes", len(set().union(*maximal))),
    ]
    branches = [(int(m, 16), DELTA[d]) for d, m in upper["replies"]]
    compiled = []
    for tag, name in [("trained", "Value"), ("frequency", "Frequency"), ("simple", "Simplicity")]:
        rows = upper["policies"][tag]
        sizes = Counter(h for _, h, _ in rows)
        edges = sum(1 for s, _, w in rows for mask, d in branches
                    if int(s, 16) & mask and not positive(w, d))
        compiled.append([name, *(sizes[i] for i in range(1, 8)), len(rows), edges])
    return dict(universe=universe, compiled=compiled)


def signed():
    history = course()[1]
    model = unpack("model/quiet-rank.zlib")
    source, universal = [], []
    for stage, labeled in zip(history["stages"], lessons(history), strict=True):
        runs = stage["runs"]
        updates = [len(runs[name]["attempts"][-1][3]) for name in ("warm", "cold")]
        k = stage["events"]
        masks = [satisfying(rows) for _, rows in labeled]
        source.append([k, len(stage["tasks"]), len(masks), sum(map(bool, masks)),
                       len(set(model[str(k)])), sum((m >> 8444) & 1 for m in masks)])
        universal.append([k, len(stage["evidence"]), len(stage["directions"]),
                          runs["warm"]["budget"], *updates])
    check(sum(r[-1] for r in source) == 239, "first hits")
    for tag in ("4", "frequency"):
        check(model[tag].index(max(model[tag])) == 8444, "first program")
    return dict(source=source, universal=universal)


def panel():
    header = json.loads(lock.JOURNAL.read_bytes().splitlines()[0])
    summary = json.loads(lock.SUMMARY.read_bytes())
    scores = summary["metrics"]
    books = list(primaries())
    check(not summary["passed"] and summary["progressive"] and not summary["best"],
          "registered criterion")
    check(sum(len(path) for i, case, keep in books for _, path in case["runs"]) == 6496,
          "total submissions")
    check(len(books) == 128 and sum(keep for _, _, keep in books) == 42, "trial size")
    check(sum(len(row["book"]["groups"]) < row["book"]["requested"]
              for _, row, _ in books) == 6, "underfilled")
    trial, difference, families = [], [], []
    for j, tag in enumerate(NAMES):
        ms = Decimal(sum(row["ns"][j] for _, row, _ in books))/1000000
        trial.append([LABEL[tag], *scores["primary"]["methods"][tag][:4],
                      ms.quantize(Decimal(".01"), rounding=ROUND_HALF_UP),
                      header["bytes"]["policy_tables"][tag]])
    for i, row, keep in books:
        if keep:
            a, b = (len(row["runs"][j][1]) for j in (3, 4))
            if a != b:
                difference.append([i, row["book"]["key"][0].capitalize(), a, b, f"{a-b:+}"])
    who = ("initial", "after2", "after3", "after4", "last", "frequency", "memory", "informed")
    for k in ("drop", "exchange", "triangle", "bucket", "new_direction", "all_feasible"):
        piece = scores[k]
        families.append([k.replace("_", " ").capitalize(), piece["n"],
                         *(piece["methods"][tag][2] for tag in who)])
    return dict(trial=trial, difference=difference, families=families)


def followup():
    report = json.loads(Path("results/routed/seven-analysis.json").read_bytes())
    paths = load(DATA, EXPECTED)
    titles = {**LABEL, "game_trained": "Seven, value", "game_frequency": "Seven, frequency",
              "game_simple": "Seven, simplicity"}
    orders, bounds, answers = [], [], []
    for tag in ("after3", "after4", "last", "frequency", "memory", "game_trained",
                "game_frequency", "game_simple"):
        count, hits, change, low, high, p, q = paths["totals"][tag]
        orders.append([titles[tag], count, hits, change, low, Fraction(p, q), high])
    floors = report["two_trial_floors"]
    for a, b in (("initial", "after2"), ("scrambled", "random"), ("local", "alternating"),
                 ("blind", "informed"), ("minimax", "minimax_vote")):
        bounds.append([LABEL[a], floors[a], LABEL[b], floors[b]])
    ranks = {p[0]: str(j) for p, j in report["ranking"]["prefixes"] if p}
    for key, data in sorted(report["classes"].items()):
        answers.append([key, ", ".join(map(str, data["cases"])), data["count"],
                        str(data["action"]), ranks[int(key)]])
    check(sum(r[1] for r in orders) == 450, "path count")
    times = json.loads(Path("results/routed/game-deploy.json").read_bytes())
    meta = times["meta"]
    check([round(median(v)/meta["arrays"]/1000, 3) for v in times["samples"]] ==
          [19.547, 16.672], "timing")
    profile = meta["profile"]
    upper, _ = read()
    clauses = {d: int(m, 16) for d, m in upper["replies"]}
    state = (1 << len(upper["menu"])) - 1
    walk = []
    for k, (w, d) in enumerate(profile["trajectory"], 1):
        bad = [z for z in profile["order"] if not positive(w, DELTA[z])]
        reply = bad[0] if bad else "Accept"
        walk.append([k, str(tuple(w)).replace(" ", ""), state.bit_count(), len(bad), reply])
        if d is not None:
            check(tuple(d) == DELTA[reply] and sum(x*y for x, y in zip(w, d, strict=True)) == 0,
                  "wrong failure or nonzero margin")
            state &= clauses[reply]
        else:
            check(not bad and k == 7, "terminal step")
    return dict(orders=orders, floors=bounds, answers=answers, walk=walk)


def verify():
    for file, digest in PINNED.items():
        check(sha256(file.read_bytes()).hexdigest() == digest, "unexpected record " + str(file))
    check(lock.offline() == "20dad1660f7fdc5c94592177e7de9693e02f8029"
          and len(lock.LIST.read_text().splitlines()) == 33, "input digest inventory")
    tables = {**synthesis(read()[0]), **signed(), **panel(), **followup()}
    check(len(tables) == 11, "table roster")
    verify_tables(PAPER.read_text(), tables)
    print("Verified 33 registered inputs, first journal, follow-up records,",
          len(tables), "paper tables and", sum(map(len, tables.values())), "rows")


if __name__ == "__main__":
    verify()
