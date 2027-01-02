"""Specificity tests. All data below are development data."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.gatelearn import basic, combinations, cover, dictionary
from algofoundry.gatecodec import ensure
from bench.gate_fit import MODEL, encoded, scan, record
from bench.gate_sources import fingerprint, training

EXPOSED = Path("results/gates/exposure.zlib")
CONTROL = Path("model/gate-recent.json")
OLD = Path("results/gates/pilot.zlib")
ANSWERS = Path("results/gates/answers.json")


def optimal_set(labels):
    w = min(labels)
    return sum(1 << k for k, y in enumerate(labels) if y == w)


def answers(binary, rows):
    lib = list(map(tuple, json.loads(MODEL.read_bytes())["components"]))
    costs = scan(binary, rows, lib)
    return sorted(set(map(optimal_set, costs)))


def prior(rows):
    raw = zlib.decompress(OLD.read_bytes())
    ensure(len(raw) == 1960*16 and sha256(raw).hexdigest() ==
           "502fe47b745ecde55caeab671a9b41639eae62942ede28b21718b580be366890",
           "pilot history")
    seen = {raw[i:i+16] for i in range(0, len(raw), 16)}
    seen.update(fingerprint(y)[:16] for y in rows)
    return b"".join(sorted(seen))


def recent(binary, rows, ends):
    """Same construction, trained exclusively on the last block."""
    y = rows[ends[-2]:]
    initial = basic()
    labels = scan(binary, y, initial)
    parts, grow = cover(dictionary(labels)[0], 25)
    more = combinations(initial, parts)
    fresh = scan(binary, y, more)
    catalog = initial+more
    all_labels = [a+b for a, b in zip(labels, fresh, strict=True)]
    live, log = cover(dictionary(all_labels)[0], 32, True)
    return dict(calls=len(y)*len(catalog), course=len(y), grow=grow, log=log,
                labels=record(all_labels), library=[catalog[k] for k in live])


if __name__ == "__main__":
    engine = str(Path(sys.argv[1]).resolve())
    rows, _, ends, _ = training()
    ensure(encoded(answers(engine, rows)) == ANSWERS.read_bytes(), "answer sets changed")
    ensure(prior(rows) == zlib.decompress(EXPOSED.read_bytes()), "exposure list changed")
    ensure(encoded(recent(engine, rows, ends)) == CONTROL.read_bytes(), "recent fit changed")
    print("Checked final-block training and all exposure signatures.")
