"""Post-study robustness audit. Does a successful calibration imply a guarantee?

Run from the project root. Existing models and all archive bytes are inputs
only. Report each exact failure threshold separately from the choices in the
registered experiment. The repair enumeration has access to the true ratios.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import gcd
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.calibrated_layouts import CHANNELS
from algofoundry.cancellation import require
from algofoundry.ratio_budget import indicator, influence, invert, witness
from bench.reduction_panel import bank, layout


OUT = Path("results/ratios/study.json")
HISTORY = Path("results/reduction/history.zlib")
MODELS = (Path("model/cancellation.json"), Path("model/cancellation-net.json"))
NAMES = ("learned", "field", "neural", "snapped")


def corrected(row, truth, mask):
    """Substitute ratios at the selected positions and preserve all other ratios."""
    w = [1]
    for i in range(len(row)-1):
        base = truth if mask >> i & 1 else row
        a, b = base[i], w[-1]*base[i+1]
        d = gcd(a, b)
        if a != d:
            w = [x*(a//d) for x in w]
        w.append(b//d)
    return w


def choices(row):
    """Compute first-choice accuracy for each new pool size on the paid path."""
    report = {}
    data = json.loads(zlib.decompress(HISTORY.read_bytes()))
    for name, d, m, _, tapes in data["inputs"]:
        if not name.startswith("sparse-"):
            continue
        paid = data["histories"][name][-1]
        sizes = None
        for mode in NAMES:
            first = {}
            for tag, j, v, _ in paid[mode+"-paid"][-1]:
                if tag == "control":
                    first.setdefault(j, v)
            if sizes is None:
                sizes = list(first)
            require(sizes == list(first), "different pool trace")
            for j, v in first.items():
                n = d-m-j
                def score(w, t):
                    return abs(sum(x*y for x, y in zip(w, t[:n+1], strict=True)))
                true = row("learned", n, 1, 1)
                active = [c for c, t in enumerate(tapes) if score(true, t)]
                require(len(active) == 1, "expected sparse response")
                w = row(mode, n, 1, 1)
                winner = max(range(len(CHANNELS)), key=lambda i: score(w, tapes[i]))
                require(CHANNELS[winner] == v, "first choice differs")
                record = report.setdefault(n, Counter())
                record[mode] += int(winner == active[0])
    require(sum(x["learned"] for x in report.values()) == 225, "pool count")
    return {str(n): dict(x) for n, x in sorted(report.items())}


def repairs(w, truth):
    """All subsets of realized ratio replacements. Bit i repairs position i."""
    n = len(w)-1
    good = [indicator(corrected(w, truth, v)) < 1 for v in range(1 << n)]
    levels = [sum(g for v, g in enumerate(good) if v.bit_count() == t)
              for t in range(n+1)]
    best = min((v.bit_count(), v) for v, g in enumerate(good) if g)
    harmful = sum(g and not good[v | (1 << i)]
                  for v, g in enumerate(good) for i in range(n) if not (v >> i & 1))
    weights = influence(n)
    order = sorted(range(n), key=lambda i: -weights[i])
    first = next(t for t in range(n+1) if good[sum(1 << i for i in order[:t])])
    return dict(safe_by_size=levels, best_mask=best[1], first_by_influence=first,
                lost_certificates=harmful)


def case(row):
    """Turn an extremizer at order five into the first two traces of a real layout."""
    rival, target = witness(row("neural", 5, 1, 1))
    # At order six leave the second sensor responsive with magnitude one.
    def extend(tape, desired):
        # Recover all six responses by pairwise sums, then invert seven of them.
        y = []
        v = tape
        while v:
            y.append(v[0])
            v = [a+b for a,b in zip(v, v[1:])]
        extended = invert(y+[desired])
        require(extended[:-1] == tape, "trace extension")
        return extended
    taps = [extend(rival, 0), extend(target, 1)]+[[0]*7 for _ in range(4)]
    spec = ["order-five", 8, 2, 192, taps]
    R, cap, count, data = layout(row, "post-study", spec)
    runs = {mode: data[mode+"-blind"] for mode in ("learned", "neural", "snapped")}
    require(runs["learned"][0] and runs["snapped"][0] and not runs["neural"][0],
            "unexpected example")
    return dict(input=spec, last_row=R, capacity=cap, optimum=count, runs=runs)


def study():
    row = bank()
    actual = choices(row)
    by_order = {}
    for n in range(1, 33):
        info = {}
        truth = row("learned", n, 1, 1)
        require(indicator(truth) == 0, "exact rule")
        for mode in ("neural", "snapped"):
            w = row(mode, n, 1, 1)
            last = corrected(w, truth, 1 << (n-1))
            eta = max(max(r, 1/r)-1 for r in
                      (Fraction(x*b, y*a) for a, b, x, y in zip(truth, truth[1:], w, w[1:])))
            entry = dict(indicator=str(indicator(w)), last_only=str(indicator(last)),
                         max_factor_increment=str(eta))
            if n <= 10:
                entry.update(repairs(w, truth))
            info[mode] = entry
        by_order[str(n)] = info
    return dict(inputs={str(p): sha256(p.read_bytes()).hexdigest()
                        for p in (HISTORY, *MODELS)},
                first_choice=actual, orders=by_order, witness=case(row))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="create a missing report once")
    args = parser.parse_args()
    data = study()
    raw = (json.dumps(data, sort_keys=True, separators=(",", ":"))+"\n").encode()
    if args.record:
        OUT.parent.mkdir(exist_ok=True)
        with OUT.open("xb") as f:
            f.write(raw)
    require(OUT.read_bytes() == raw, "study differs")
    print("First response on the 225 sparse task and pool-size pairs")
    for n, row in data["first_choice"].items():
        print(n, row)
    for mode in ("neural", "snapped"):
        info = [a[mode] for a in data["orders"].values()]
        for field in ("indicator", "last_only"):
            print(mode, field, "certified orders",
                  [i for i, v in enumerate(info, 1) if Fraction(v[field]) < 1])
        print("safe to unsafe single edits", sum(r.get("lost_certificates", 0) for r in info))
    print("Checked sparse first choices and the separate constructed example")


if __name__ == "__main__":
    main()
