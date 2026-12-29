"""Fixed paired tests for the prospective panel. Count every generated case."""
from argparse import ArgumentParser
from collections import Counter
from io import StringIO
from pathlib import Path
import csv
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.response_lock import ROOT, canonical, history, verify_events, require
from verification.response_oracle import archive
from verification.response_panel import RULES, FAMILIES

COLUMNS = ("cases","exact_baseline","free","optimum","improvable","after_one","after_four",
           "first_hits","four_hits","paid_one","paid_four","proof_cost","oracle")
HANDS = ("floor","strict_floor","period","shift","hybrid","forecast","retrieve","shuffle","adaptive")
EARLY = ("initial","counts","paths")
SEPARATE = ("counts_alone","paths_alone","products_alone")
ALL_OTHER = tuple(v for v in RULES if v!="final")


def detail(result, mode):
    initial,free,minimum,oracle,_,plans = result
    trials,proof,(one,four,full) = plans[mode]
    require(full[0]==minimum and len(proof)>=oracle and
            minimum<=four[0]<=one[0]<=free[0]<=initial, "incorrect price order")
    return [1,initial,free[0],minimum,int(free[0]>minimum),one[0],four[0],
            int(one[0]==minimum),int(four[0]==minimum),int(bool(trials)),
            len(trials),len(proof),oracle]


def aggregate(items):
    summary, pairs = {}, {}
    for method in RULES:
        rows = [detail(result,method) for result in items]
        records = zip(*rows,strict=True)
        summary[method] = dict(zip(COLUMNS,map(sum,records),strict=True))
        if method == "final":
            continue
        pairs[method] = {}
        for key in ("after_one","after_four","proof_cost"):
            pos = COLUMNS.index(key)
            diff = Counter()
            for result,row in zip(items,rows,strict=True):
                x,y = detail(result,"final")[pos],row[pos]
                diff["wins" if x<y else ("ties" if x==y else "losses")] += 1
            pairs[method][key] = [diff[h] for h in ("wins","ties","losses")]
    return summary,pairs


def evaluate(records):
    groups = {"fixed":[],"early":[],"late":[],"expanded":[]}
    for f in FAMILIES:
        for suffix in ("fixed","early","late","expanded"):
            groups[f+"-"+suffix] = []
    for spec, trial in records:
        f = spec[0].split("-")[0]
        for key, value in [("fixed",trial[0]),("early" if spec[1]<=60 else "late",trial[0])]:
            groups[key].append(value)
            groups[f+"-"+key].append(value)
        if spec[1]>60:
            groups["expanded"].append(trial[1])
            groups[f+"-expanded"].append(trial[1])
    require(len(records)==256 and all(len(x)==(256 if k=="fixed" else
            128 if k in ("early","late","expanded") else 64 if k.endswith("-fixed") else 32)
            for k,x in groups.items()),"incomplete panel")
    table,pairs = {},{}
    out = StringIO()
    csvout = csv.writer(out,lineterminator="\n")
    csvout.writerow(["stratum","method",*COLUMNS])
    for name, subset in groups.items():
        table[name],pairs[name] = aggregate(subset)
        for method in RULES:
            csvout.writerow([name,method,*[table[name][method][x] for x in COLUMNS]])

    def better(key,others,measurement="after_one"):
        row = table[key]
        return row["final"][measurement]<min(row[m][measurement] for m in others)
    def monotone(key):
        return all(table[key][a]["after_one"] > table[key][b]["after_one"]
                   for a,b in zip(EARLY, ("counts","paths","final")))
    flags = {
        "best_first": better("fixed",ALL_OTHER),
        "learned_beyond_prior": better("fixed",("initial","permuted",*HANDS)),
        "strict_progression": monotone("fixed"),
        "better_than_refits": better("fixed",("pooled","reverse",*SEPARATE)),
        "four_purchase_win": better("fixed",ALL_OTHER,"after_four"),
        "certification_win": better("fixed",ALL_OTHER,"proof_cost"),
        "shift_win": all(better(k,ALL_OTHER) for k in ("late","expanded")),
        "family_win": all(better(f+"-fixed",ALL_OTHER) for f in FAMILIES),
    }
    flags["strong_cumulative"] = all(flags.values())
    return out.getvalue().encode(), canonical(dict(flags=flags,pairs=pairs))


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    data = archive(ROOT/"panel.zlib",mb=32)
    verify_events(history(),data)
    grouped, paired = evaluate(data)
    for p, b in ((ROOT/"comparison.csv",grouped),(ROOT/"decisions.json",paired)):
        if args.record:
            with p.open("xb") as f:
                f.write(b)
        require(p.read_bytes()==b,"different derived report")
    print(json.loads(paired)["flags"])
