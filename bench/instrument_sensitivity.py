"""Exact post-study census. No re-selection of a checkpoint is performed."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
from algofoundry.loss_classes import check,distribution,losses

BASE = Path("results/instruments")
RIVALS = ("centroid","fixed","beam-09","beam-14")
FAMILIES = ("ray","moment")


def dump(x):
    return (json.dumps(x, sort_keys=True, separators=(",",":"), allow_nan=False)+"\n").encode()


def stamp(x):
    return sha256(dump(x)[:-1]).hexdigest()


def read():
    def local(file):
        return json.loads((BASE/file).read_bytes())
    audit = local("check.json")
    ranges = local("tie-check.json")
    model = json.loads(Path("results/centering/optima.json").read_bytes())
    rows,trace,answers = [],[],{name:[] for name in ("learned",*RIVALS)}
    with ZipFile(BASE/"cases.zip") as panel, ZipFile(BASE/"windows.zip") as w:
        tasks = json.loads(panel.read("source/inputs.json"))["tasks"]
        report = json.loads(w.read("tie-run/tie-groups.json"))
        check(stamp(report)==ranges["root"] and stamp(model)==report["models"] and
              stamp(audit)==report["registry"], "unverified tie experiment")
        for task in tasks:
            path = task["key"]+".json"
            case = json.loads(panel.read("panel/local/"+path))
            ref = json.loads(panel.read("source/reference/"+path))
            row = json.loads(w.read("tie-run/ties/"+path))
            check(stamp(task)==row["source"] and row["key"]==case["key"]==task["key"],"key")
            rows.append(row)
            trace.append([stamp(ref),stamp(case)])
            for name in answers:
                answers[name].append(sum(not t["success"] for t in case["runs"][name]["trials"]))
    check(len(rows)==960 and stamp(rows)==report["cases"] and stamp(trace)==audit["records"],
          "unbound case table")
    return rows,model["models"][-1],answers,ranges


@lru_cache(None)
def probability(abs_blocks,gain):
    """Drop zero blocks. Every subset of the remaining signs has equal weight."""
    values = Counter({0:1})
    for d in abs_blocks:
        nxt = Counter()
        for s,w in values.items():
            nxt[s+d]+=w
            nxt[s-d]+=w
        values = nxt
    return Fraction(sum(w for s,w in values.items() if s>=gain), 1<<len(abs_blocks))


def assessment(blocks,answers,costs):
    tails = {}
    savings = []
    for name in RIVALS:
        groups = [sum(answers[name][i]-costs[i] for i in ids) for ids in blocks]
        total = sum(groups)
        magnitudes = tuple(sorted(abs(g) for g in groups if g))
        tails[name] = probability(magnitudes,total)
        savings.append(total)
    return min(savings),max(tails.values())


def census(rows,model,answers,bounds):
    all_cuts,midpoints = distribution(rows,model)
    canonical = sum(x<<(2*i) for i,x in enumerate(answers["learned"]))
    check(canonical in midpoints and canonical in all_cuts, "absent endpoint trajectory")
    by_group = {}
    for family in FAMILIES:
        for subset in ("","-shift"):
            blocks = {}
            for i,row in enumerate(rows):
                key = row["key"]
                if key.startswith(family+"-") and key.endswith(subset):
                    blocks.setdefault(key.rsplit("-",1)[0],[]).append(i)
            check(len(blocks)==160 and all(len(a)==(1 if subset else 3) for a in blocks.values()),
                  "layout coverage")
            by_group[family+subset] = list(blocks.values())
    def entry(word):
        costs = losses(word,len(rows))
        totals = dict(total=sum(costs))
        result = {}
        for group,ids in by_group.items():
            totals[group] = sum(costs[i] for v in ids for i in v)
            result[group] = assessment(ids,answers,costs)
        def decision(suffix):
            a,b = [result[f+suffix] for f in FAMILIES]
            positive = min(a[0],b[0])>0
            limit = max(a[1],b[1])
            return dict(lower=positive,passes=positive and 20*limit<1,worst_p=str(limit))
        return dict(loss=totals, full=decision(""), shifted=decision("-shift"),
                    multiplicity=all_cuts[word], midpoints=midpoints[word],
                    canonical=word==canonical, signature=sha256(bytes(costs)).hexdigest())
    items = [entry(x) for x in sorted(all_cuts)]
    check(len({d["signature"] for d in items})==len(items), "loss vector identity")
    for key,groups in bounds["groups"].items():
        col = [v["loss"][key] for v in items]
        check([min(col),max(col)]==groups[3], "inconsistent attainable endpoint "+key)
    def reduce(key):
        active = [r for r in items if r[key]]
        def count(test):
            selected = [r for r in active if test(r)]
            return [len(selected),sum(r[key] for r in selected)]
        def decision(type_):
            optimum = min(Fraction(r[type_]["worst_p"]) for r in active)
            return dict(lower=count(lambda r:r[type_]["lower"]),
                        passing=count(lambda r:r[type_]["passes"]),
                        best_worst_p=str(optimum),
                        minimizing=count(lambda r:Fraction(r[type_]["worst_p"])==optimum))
        joint = sorted({(q["loss"]["ray"],q["loss"]["moment"]) for q in active})
        table = [[x,y,*count(lambda r:(r["loss"]["ray"],r["loss"]["moment"])==(x,y))]
                 for x,y in joint]
        return dict(size=count(lambda r:True), full=decision("full"),
                    shifted=decision("shifted"), joint=table)
    return dict(panel=bounds["root"], classes=items,
                all_cuts=reduce("multiplicity"), midpoint=reduce("midpoints"))


if __name__=="__main__":
    data = census(*read())
    payload = dump(data)
    dest = BASE/"sensitivity.json"
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(payload)
    check(payload==dest.read_bytes(), "different sensitivity census")
    for key in ("all_cuts","midpoint"):
        print(key, {k:v for k,v in data[key].items() if k!="joint"})
    print("loss pairs",len(data["all_cuts"]["joint"]), "bytes",len(payload))
