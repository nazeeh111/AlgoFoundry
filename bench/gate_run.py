"""Replay the first full activation experiment. This command never records a new result."""
from hashlib import sha256
from pathlib import Path
from time import process_time_ns, monotonic_ns
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.gatecodec import Image, ensure
from bench.bittruth import GATES, FRACTIONS
from bench.gate_fit import encoded
from bench.gate_precision import study
from bench.gate_protocol import run_panel, score
from verification.gate_reference import check_report

PANEL = Path("results/gates/assessment.json")
TRACE = Path("results/gates/choices.zlib")
IMAGES = Path("model/gate-images.zlib")
EXPENSE = Path("results/gates/costs.json")
ORDER = [f+str(p) for p in FRACTIONS for f in GATES]


def entry(image):
    return [image.fraction, image.index.hex(), image.records.hex(), image.payload.hex()]


def restore(row):
    return Image(row[0], *(bytes.fromhex(v) for v in row[1:]))


def assemble(reports, images, ledgers):
    """Canonicalize table order before any exclusion or summary."""
    ledger = {tag: ledgers[tag] for tag in ORDER}
    result = score(ledger)
    result["reference"] = reports
    result["sizes_bytes"] = {k: [len(v.index), len(v.records), len(v.payload), v.size()]
                             for k, v in images.items()}
    return {PANEL: encoded(result), TRACE: encoded(ledger),
            IMAGES: encoded({k: entry(v) for k, v in images.items()})}


def execute(fraction):
    wall = monotonic_ns()
    cpu = process_time_ns()
    report, words = study(fraction)
    cost = dict(truth=process_time_ns()-cpu)
    start = process_time_ns()
    images, history, paid = run_panel({(fraction, f): words[f] for f in GATES})
    cost.update(search=process_time_ns()-start, within_search=paid)
    start = process_time_ns()
    decoded = {}
    from bench.gate_protocol import libraries
    library = libraries()["components"]
    for f in GATES:
        image = restore(entry(images[f+str(fraction)]))
        decoded[f] = [image.evaluate(i, library) for i in range(65536)]
        ensure(words[f] == decoded[f], "transport changed a word")
    check_report(fraction, decoded, report)
    cost.update(reference=process_time_ns()-start, process=process_time_ns()-cpu,
                wall=monotonic_ns()-wall)
    return report, images, history, cost


def replay():
    """Read the report and histories on disk before undertaking the expensive replay."""
    prior = {p: zlib.decompress(p.read_bytes()) if p.suffix == ".zlib" else p.read_bytes()
             for p in (PANEL, TRACE, IMAGES)}
    measurements = json.loads(EXPENSE.read_bytes())
    reports, encoded_tables, logs = {}, {}, {}
    for p in FRACTIONS:
        r, i, h, t = execute(p)
        reports[str(p)] = r
        encoded_tables.update(i)
        logs.update(h)
        ensure(t.keys() == measurements[str(p)].keys(), "timing inventory")
        print(p, "process ns", t["process"], "elapsed ns", t["wall"])
    result = assemble(reports, encoded_tables, logs)
    for path, value in result.items():
        ensure(prior[path] == value, ("reproduction mismatch", path))
        print(path, sha256(value).hexdigest())
    totals = json.loads(result[PANEL])
    print("Fresh", totals["kept"], "of", totals["physical"], "tiles")
    print("Outcome", totals["passed"], totals["claims"])


if __name__ == "__main__":
    replay()
