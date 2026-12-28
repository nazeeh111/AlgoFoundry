"""Post-study intervention audit. Exact subsets of pool sizes for each layout.

The primary rule costs one edit per changed occurrence. A second rule
charges one change for all visits to the same pool size. No model is
retrained. We count both along the true path and independently enumerate
edits in the actual search, including trajectories that leave that path.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import comb
from pathlib import Path
import json
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.reduction_panel import bank, ranking
from algofoundry.calibrated_layouts import CHANNELS, Instrument, pooled
from tools.reduction_lock import check_journal, history, canonical, require


def audit():
    seed = history()
    root = Path("results/reduction")
    blob = (root/"history.zlib").read_bytes()
    source = json.loads(zlib.decompress(blob))
    check_journal(seed, source)
    menus = bank()
    modes = ("initial", "field", "lookup", "neural", "snapped", "position_shift", "learned")
    summary = {}
    runs = []
    total_variants = 0
    for name, d, m, D, tapes in source["inputs"]:
        if not name.startswith(("sparse-", "diffuse-")):
            continue
        family = name.split("-")[0]
        k = d-m
        task = Instrument.make(d, m, tapes)
        old = source["histories"][name][-1]
        route = old["learned-blind"][-1][:-1]
        width = (d+m-1)//m
        active = {}
        for j in range(1, width+1):
            active[j] = {v:sum(comb(k-j,i)*z[i] for i in range(k-j+1))
                         for v,z in zip(CHANNELS,tapes)}
            require(any(active[j].values()), "no active arm")
        empty = [i+1 for i, (tag,A,v,h) in enumerate(route) if not (A & D)]
        necessary = sorted({route[i-1][1].bit_count() for i in empty})
        success = Fraction(1)
        for j in necessary:
            success *= Fraction(sum(v != 0 for v in active[j].values()),len(CHANNELS))

        def ask(A, v):
            j = A.bit_count()
            delta = -1 if v == 1 else active[j][v]
            return task.baseline(j,v) + (delta if not A & D else 0)

        winners = {j: next(v for v,h in a.items() if h) for j,a in active.items()}
        row = {"name":name, "necessary":necessary, "empty":empty, "random":str(success)}
        section = summary.setdefault(family, Counter())
        section["tasks"] += 1
        section["critical_sizes"] += len(necessary)
        section["empty_queries"] += len(empty)
        # Every independent subset of size decisions is eligible for repair.
        for mode in modes:
            best = {j: ranking(menus,mode,k-j,1,1,tapes,seed+"/"+name)[0]
                    for j in range(1,width+1)}
            bad = [i for i in empty if not active[route[i-1][1].bit_count()][best[route[i-1][1].bit_count()]]]
            wrong = sorted({route[i-1][1].bit_count() for i in bad})
            require((not bad) == bool(old[mode+"-blind"][0]), "direct result")
            # Brute-force all changes for all pool sizes, not just the critical ones.
            feasible = []
            for mask in range(1 << width):
                def pick(n,z,seen):
                    j = k-n
                    v = winners[j] if mask & (1<<(j-1)) else best[j]
                    return [v]+[x for x in CHANNELS if x != v]
                log = []
                side, h, correct = pooled(task,pick,ask,log=log)
                total_variants += 1
                if mask == 0:
                    require([list(s) for s in log] == old[mode+"-blind"][-1], "changed base")
                if correct:
                    require([s[1] for s in log[:-1]] == [s[1] for s in route], "alternative path")
                    feasible.append(mask)
                require(correct == all(mask & (1<<(j-1)) for j in wrong), ("edit criterion",name,mode))
            require(len(feasible) == 1 << (width-len(wrong)), "number of repairs")
            require(min(x.bit_count() for x in feasible) == len(wrong), "minimum edits")
            section[mode+"_visits"] += len(bad)
            section[mode+"_sizes"] += len(wrong)
            section[mode+"_one_visit"] += len(bad) <= 1
            section[mode+"_one_size"] += len(wrong) <= 1
            row[mode] = [bad, wrong]
        runs.append(row)
    for f, block in summary.items():
        selected = [r for r in runs if r["name"].startswith(f+"-")]
        block["expected_random_exact"] = str(sum(Fraction(r["random"]) for r in selected))
        block["critical_histogram"] = dict(sorted(Counter(str(len(r["necessary"])) for r in selected).items()))
    require(len(runs)==128,"case count")
    return dict(source=sha256(blob).hexdigest(), summary=summary, programs=total_variants, runs=runs)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    args = p.parse_args()
    report = audit()
    data = canonical(report)
    file = Path("results/reduction/repairs.json")
    if args.create:
        with file.open("xb") as stream:
            stream.write(data)
    require(file.read_bytes() == data, "changed repairs")
    print(report["summary"])
    print(report["programs"],report["runs"][0])
