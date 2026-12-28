"""Measure only proposal evaluation. Check every output ordering against the logged choice."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys
from time import process_time_ns
import zlib
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.reduction_panel import ARCHIVE, CHANNELS, MODES, bank, canonical, digest, locked, ranking, require


def measure(seed, raw):
    data = json.loads(zlib.decompress(raw))
    tasks = []
    for spec in data["inputs"]:
        name, p, q, density, traces = spec
        history = data["histories"][name][-1]
        tasks.append((name, p, q, density, traces, history))
    measurements = []
    for i in range(3):
        for mode in MODES[i:]+MODES[:i]:
            row = bank()
            time = Counter()
            calls = Counter()

            def charge(group, n, left, right, z, observations):
                start = process_time_ns()
                choices = ranking(row, mode, n, left, right, z, seed+"/"+name, observations)
                time[group] += process_time_ns()-start
                calls[group] += 1
                return choices

            for name, p, q, density, z, receipts in tasks:
                if name.startswith(("sparse-", "diffuse-")):
                    k = p-q
                    for stage in ("blind", "paid"):
                        history = receipts[mode+"-"+stage][-1]
                        seen = {}
                        bought = []
                        for label, A, v, h in history:
                            if v == 1:
                                continue
                            if label == "target":
                                n = k-A.bit_count()
                                if stage == "blind" and n not in seen:
                                    seen[n] = charge("array",n,1,1,z,())[0]
                                require(seen[n] == v, "replay target order")
                            if label == "control":
                                n = k-A
                                # Simulate the successes from the next target arm.
                                if n not in seen:
                                    seen[n] = list(charge("array",n,1,1,z,tuple(bought)))
                                require(seen[n].pop(0) == v, "replay calibration order")
                                chosen = next(item[2] for item in history if item[0]=="target"
                                              and item[1].bit_count()==A)
                                bought.append((n,v,int(v==chosen)))
                                if v == chosen:
                                    seen[n] = v
                else:
                    for stage in ("raw","weighted"):
                        vals = z if stage=="raw" else [[a*b for a,b in zip(t,density)] for t in z]
                        pick = charge("curve",len(density)-1,p,q,vals,())[0]
                        require(CHANNELS.index(pick) == receipts[mode+"-"+stage][0], "replay component")
            measurements.append(dict(round=i, method=mode, calls=calls, ns=time))
    return dict(records=measurements, transcript=digest(raw))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    require(not args.out.exists(), "provide an unused output path")
    result = measure(locked(), (ARCHIVE/"history.zlib").read_bytes())
    with args.out.open("xb") as f:
        f.write(canonical(result))
    print("timed",len(result["records"]),"method runs")
