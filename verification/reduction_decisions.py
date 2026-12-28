"""Calculate the declared reuse decisions from an independently verified panel."""
from argparse import ArgumentParser
from pathlib import Path
import json
import runpy
import zlib

V = runpy.run_path(str(Path(__file__).with_name("reduction_panel.py")))
require = V["insist"]
ROOT = Path("results/reduction")


def assess():
    checked = V["verify"](ROOT)
    data = json.loads(zlib.decompress((ROOT/"history.zlib").read_bytes()))
    group = json.loads((ROOT/"study.json").read_bytes())["totals"]
    cases = {s[0]: s for s in data["inputs"]}
    out = data["histories"]

    def paired(family, suffix, mode, part="all"):
        wins, ties, losses = 0, 0, 0
        earlier = now = 0
        for name, s in cases.items():
            if not name.startswith(family+"-"):
                continue
            upper = int(name.split("-")[1]) >= 32
            if "shift" in part and not upper or "regular" in part and upper:
                continue
            if "valid" in part and s[1] >= 3 or "abstain" in part and s[1] < 3:
                continue
            scores = out[name][-1]
            a, b = scores["learned-"+suffix], scores[mode+"-"+suffix]
            if family in V["GROUPS"][:2]:
                x, y = a[0], b[0]
            else:
                x, y = a[1], b[1]
                if mode == "field" and s[1] >= 3:
                    require(b[0] == 0, "invalid field fallback")
            wins += x > y
            ties += x == y
            losses += x < y
            earlier += y
            now += x
        return [now, earlier, wins, ties, losses]

    trials = {}
    for f in V["GROUPS"]:
        for suffix in (("blind",) if f in V["GROUPS"][:2] else ("raw","weighted")):
            table = {}
            for mode in V["METHODS"]:
                table[mode] = {part:paired(f,suffix,mode,part) for part in ("all","regular","shift")}
                if mode == "field" and f in V["GROUPS"][2:]:
                    for part in ("valid","abstain","valid-regular","valid-shift"):
                        table[mode][part] = paired(f,suffix,mode,part)
                    require(sum(table[mode]["valid"][2:]) == 32
                            and sum(table[mode]["abstain"][2:]) == 32, "coverage")
            trials[f+"-"+suffix] = table

    exact = all(trials[f][a]["all"] == [64,64,0,64,0]
                for f in ("sparse-blind","diffuse-blind","polynomial-raw",
                          "polynomial-weighted","rational-weighted")
                for a in ("classical","second","last","words","reverse","no_prediction","normalized"))
    same = ("second","last","words","reverse","no_prediction","normalized","classical")
    for name, receipt in out.items():
        for key, value in receipt[-1].items():
            mode, suffix = key.split("-")
            if mode in same:
                require(value == receipt[-1]["learned-"+suffix], ("invariance", name, key))
    require(exact, "expected algebraic reuse did not replicate")
    comparison = True
    for f in ("sparse-blind", "polynomial-raw"):
        for a in ("initial","field"):
            result = trials[f][a]
            comparison &= result["all"][0] >= result["all"][1]+8
            comparison &= result["shift"][0] > result["shift"][1]
    valid = trials["polynomial-raw"]["field"]
    comparison &= all(valid[k][0] > valid[k][1] for k in ("valid","valid-shift"))
    savings = {f: {m:group[f][m+"-paid"]["calls"]-group[f]["learned-paid"]["calls"]
                   for m in V["METHODS"]} for f in V["GROUPS"][:2]}
    cheaper = all(savings["sparse"][m] > 0 for m in
                  ("field","neural","snapped","lookup","feedback","magnitude","random"))
    drop = group["rational"]["learned-weighted"]["exact"]-group["rational"]["learned-raw"]["exact"]
    stronger = all(trials[f][m]["all"][0] > trials[f][m]["all"][1]
                   for f in ("sparse-blind","diffuse-blind","polynomial-weighted","rational-weighted")
                   for m in ("second","last","classical"))
    flags = dict(exact_reuse=exact, benefit_of_fitting=comparison, lower_experiment_cost=cheaper,
                 representation_shift=drop >= 8, strong_cumulative_superiority=stronger)
    return dict(verification=checked, flags=flags, raw_drop=drop, paid_savings=savings, paired=trials)


if __name__ == "__main__":
    options = ArgumentParser(description=__doc__)
    options.add_argument("--create", action="store_true")
    result = assess()
    path = ROOT/"decisions.json"
    if options.parse_args().create:
        with path.open("xb") as f:
            f.write(V["pack"](result))
    require(path.read_bytes() == V["pack"](result), "different decisions")
    print(result["flags"])
