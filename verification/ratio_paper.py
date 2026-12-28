"""Offline training and manuscript check, independent of Git or network access.

Checks the archived bytes against the included registration and experiment
journal. Only the full-history verifier can authenticate the original order
of revisions. Run from project root or anc/ in the manuscript bundle.
"""
from hashlib import sha256
from pathlib import Path
import csv
import json
import runpy
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench import cancellation_train, cancellation_net
from bench.reduction_panel import census, canonical
from tools.reduction_lock import check_journal, validate
from verification import reduction_panel as ref

BASE = Path("results/reduction")
SEED = "4a13e98efacd54b010a097960ef21bea1b946a2b"
LABELS = {
    "Initial": "initial",
    "First checkpoint": "field",
    "Neural": "neural",
    "Rounded neural": "snapped",
    "Nearest saved ratio": "lookup",
    "Shift coefficients by one": "position_shift",
    "Unsigned magnitude": "magnitude",
    "Adaptive feedback": "feedback",
    "Seeded shuffle": "random",
    "Final program": "learned",
    "Rescaled first checkpoint": "normalized",
    "Classical reduction": "classical",
}
CONTROLS = ("last", "second", "reverse", "words", "no_prediction", "normalized", "classical")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def trained():
    archive, program = cancellation_train.train()
    sign = Path("results/cancellation")
    check(canonical(archive) == (sign/"training.json").read_bytes(), "training archive")
    check(canonical(program) == Path("model/cancellation.json").read_bytes(), "integer program")
    replay = runpy.run_path("verification/cancellation.py")["run"]()
    check(canonical(replay) == (sign/"verification.json").read_bytes(), "integer replay")
    net = cancellation_net.fit()
    check(canonical(net) == Path("model/cancellation-net.json").read_bytes(), "neural weights")
    print("Both trained models and all five integer training histories reproduced", flush=True)


def bindings():
    check((BASE/"seed.txt").read_text() == SEED+"\n", "wrong seed")
    manifest = BASE/"inputs.txt"
    names = manifest.read_text().splitlines()
    check(len(names) == 24 and names == sorted(set(names)), "protocol manifest")
    checks = {}
    for name in [str(manifest), *names]:
        p = Path(name)
        check(p.resolve() == Path.cwd()/p and p.parts[0] in (
            "algofoundry", "results", "bench", "docs", "model", "tests", "tools", "verification")
            and not p.is_absolute() and ".." not in p.parts, "nonlocal protocol file")
        checks[name] = sha256(p.read_bytes()).hexdigest()
    validate(SEED, SEED, (BASE/"registration.json").read_bytes(), checks)
    check((BASE/"history.zlib").stat().st_size < 500000, "archive size")
    raw = (BASE/"history.zlib").read_bytes()
    study = json.loads((BASE/"study.json").read_bytes())
    check(sha256(raw).hexdigest() == study["transcript"], "archive digest")
    dec = zlib.decompressobj()
    expanded = dec.decompress(raw, 8*1024*1024)
    check(dec.eof and not dec.unused_data and not dec.unconsumed_tail, "archive format")
    data = json.loads(expanded)
    check_journal(SEED, data)
    regenerated, packed = census(SEED)
    # Compressed byte streams can differ between zlib builds.
    check(zlib.decompress(packed) == expanded, "different generated inputs or choices")
    check({**regenerated, "transcript": study["transcript"]} == study, "summary")
    print("Protocol files, journal, complete regenerated tasks and decisions agree", flush=True)
    return data


def table_values(data, mode):
    out = data["histories"]
    def group(f, suffix, index):
        return sum(record[-1][mode+"-"+suffix][index]
                   for name, record in out.items() if name.startswith(f+"-"))
    return [group("sparse", "blind", 0), group("diffuse", "blind", 0),
            group("polynomial", "raw", 1), group("rational", "raw", 1),
            group("rational", "weighted", 1), group("sparse", "paid", 3)]


def panel(data):
    rank = ref.replay_models()
    decisions = readings = 0
    check(len(data["inputs"]) == len(data["histories"]) == 256, "panel size")
    for case in data["inputs"]:
        name = case[0]
        family, index = name.split("-")
        check(case == ref.settings(SEED, family, int(index)), "different draw")
        rec = data["histories"][name]
        if family in ("sparse", "diffuse"):
            ref.check_layout(rec, case, rank, SEED)
            readings += sum(entry[3] for entry in rec[-1].values())
        else:
            ref.check_curve(rec, case, rank, SEED)
        for k, v in rec[-1].items():
            method, condition = k.split("-")
            if method in CONTROLS:
                check(v == rec[-1]["learned-"+condition], "comparison trajectory differs")
        decisions += len(rec[-1])
    check((decisions, readings) == (8704, 68583), "wrong totals")

    source = Path("paper/ratios/ratios.tex")
    if not source.is_file():
        source = Path("../ratios.tex")
    text = source.read_text()
    keys = ("sparse_exact", "diffuse_exact", "polynomial_raw_exact", "rational_raw_exact",
            "rational_weighted_exact", "sparse_paid_total")
    with (BASE/"comparison.csv").open() as f:
        items = list(csv.DictReader(f))
    check([r["method"] for r in items] == list(ref.METHODS), "incomplete controls")
    for item in items:
        check([int(item[key]) for key in keys] == table_values(data, item["method"]),
              "reported comparison disagrees")
    tabular = text.split(r"\tab{panel}")[1].split(r"\end{tabular}")[0]
    rows = [line for line in tabular.splitlines() if "&" in line][1:]
    expected = [name+" &"+"&".join(f"{x:,}" for x in table_values(data, method))+r"\\"
                for name, method in LABELS.items()]
    check(rows == expected, "manuscript table does not match data")
    print("Independent replay checked", decisions, "decisions and", readings, "readings")
    print("All 17 methods and 12 printed comparison rows match. Check Git chronology separately.")


if __name__ == "__main__":
    trained()
    panel(bindings())
