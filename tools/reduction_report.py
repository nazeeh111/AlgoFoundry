"""Derive the compact paired comparison and clock summary from verified records."""
from collections import Counter
from csv import writer
from io import StringIO
from pathlib import Path
from statistics import median
from hashlib import sha256
import json
import runpy
import zlib

BASE = Path("results/reduction")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def summary():
    ev = runpy.run_path("verification/reduction_decisions.py")
    report = ev["assess"]()
    check(ev["V"]["pack"](report) == (BASE/"decisions.json").read_bytes(), "wrong decisions")
    totals = json.loads((BASE/"study.json").read_bytes())["totals"]
    times = json.loads((BASE/"clock.json").read_bytes())
    raw = (BASE/"history.zlib").read_bytes()
    check(sha256(raw).hexdigest() == times["transcript"], "unrelated clock file")
    data = json.loads(zlib.decompress(raw))
    out = StringIO()
    csv = writer(out, lineterminator="\n")
    methods = ev["V"]["METHODS"]
    check(len(times["records"]) == 3*len(methods), "clock record count")
    heading = ["method"]
    for g in ("sparse","diffuse"):
        heading.extend(g+"_"+k for k in ("exact","target","paid_target","controls","paid_total"))
    for g in ("polynomial","rational"):
        for h in ("raw","weighted"):
            heading.extend([g+"_"+h+"_exact",g+"_"+h+"_retained_ppm_sum"])
    heading.extend(("array_ranks","array_ns","curve_ranks","curve_ns"))
    csv.writerow(heading)
    for method in methods:
        stats = [method]
        for f in ("sparse","diffuse"):
            blind = totals[f][method+"-blind"]
            paid = totals[f][method+"-paid"]
            stats += [blind["exact"],blind["target"],paid["target"],
                      paid["calls"]-paid["target"],paid["calls"]]
        for f in ("polynomial","rational"):
            for flag in ("raw","weighted"):
                entry = totals[f][method+"-"+flag]
                stats += [entry["exact"],entry["retained_ppm"]]
        ranks = Counter()
        for name, result in data["histories"].items():
            if name.startswith(("sparse-","diffuse-")):
                for label in ("blind","paid"):
                    log = result[-1][method+"-"+label][-1]
                    ranks["array"] += len({pool.bit_count() for kind,pool,v,h in log
                                           if kind == "target" and v != 1})
            else:
                ranks["curve"] += 2
        readings = [t for t in times["records"] if t["method"] == method]
        check(sorted(r["round"] for r in readings) == [0,1,2], "rotation")
        for domain in ("array","curve"):
            check(all(x["calls"] == ranks and type(x["ns"][domain]) is int and x["ns"][domain]>0
                      for x in readings), ("timed work",method,domain))
            stats += [ranks[domain],median(x["ns"][domain] for x in readings)]
        csv.writerow(stats)
    return out.getvalue().encode()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true")
    args = parser.parse_args()
    text = summary()
    dst = BASE/"comparison.csv"
    if args.create:
        with dst.open("xb") as f:
            f.write(text)
    check(dst.read_bytes()==text, "comparison mismatch")
    print("verified 17 methods and 51 timed runs")
