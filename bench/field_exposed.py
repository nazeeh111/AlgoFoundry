"""Predeclared exposure inventory, including the continuous arithmetic census."""
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import require
from bench.field_fit import CODE
from bench.field_sensors import FAMILIES, generate
from bench.quiet_targets import directions
from bench.routed_train import pack
from verification.balance_sources import four_representatives, constraints
from verification.quiet_balance import PROOF, DIGEST
from verification.quiet_game import concrete, load, read

EXPOSED = Path("results/field/exposed.zlib")
FIXTURE = "four-event-engineering-check"


def inventory():
    exposed = defaultdict(set)

    def add(name, ds):
        exposed[name].add(tuple(sorted(set(ds))))

    def vector(name, ds):
        if ds is not None:
            add(name, (CODE[d] for d in ds))

    for section in json.loads(Path("results/quiet/exposed.json").read_bytes()).values():
        for ds in section:
            add("archive", ds)
    for line in Path("results/quiet/attempt.jsonl").read_bytes().splitlines()[1:]:
        add("development", json.loads(line)["feedback"])
    for n in (2, 3):
        for v in product(range(1, 9), repeat=n):
            vector("arithmetic", constraints(v))
    for group in four_representatives():
        for v in sorted(group):
            vector("four", constraints(v))
    original = read()[1]
    balance = load(PROOF, DIGEST)
    face = json.loads(Path("results/routed/balance-face.json").read_bytes())
    for g in (original["books"] + original["extra"] + balance["books"] +
              [v["groups"] for v in balance["examples"].values()] + [v["groups"] for v in face]):
        add("proof", concrete(g))
    vector("fixture", directions(dict(key=("equal", 6, 0), groups=[[2, 3, 7], [4, 13], [16, 49]])))
    for n in range(4):
        for letters in combinations([(2, 3), (4, 13), (16, 24)], n):
            vector("fixture", directions(dict(key=("collision", 5, 0), groups=letters)))
    for family in FAMILIES:
        vector("fixture", directions(generate(FIXTURE, (family, 4, 0))))
    require(len(exposed["archive"]) == 521 and len(exposed["development"]) == 61
            and len(exposed["four"]) == 840, "exposure population")
    return {name: sorted(rows) for name, rows in exposed.items()}


if __name__ == "__main__":
    data = inventory()
    require(pack(data) == zlib.decompress(EXPOSED.read_bytes()), "changed exposure list")
    print("Exposed", {k: len(v) for k, v in data.items()}, "union", len(set().union(*data.values())))
