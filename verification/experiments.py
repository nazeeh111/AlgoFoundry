"""Reconcile the manuscript's tables and costs against individual trial records."""
from collections import Counter,defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from statistics import mean
import gzip
import json
import re

ROOT=Path("results")
TRIAL=ROOT/"law-output"
HERE=Path(__file__).resolve().parents[1]
FAMILIES=("split","tangent","rotation","star-only","path-only","reversal")
SEEDS=(101,211,307,401,503)


def read(path):
    raw=Path(path).read_bytes()
    return json.loads(gzip.decompress(raw) if str(path).endswith(".gz") else raw)


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def inspect():
    paper=HERE/"paper/experiments/experiments.tex"
    if not paper.exists():
        paper=HERE.parent/"experiments.tex"
    src=paper.read_text()
    check(len(re.findall(r"\\bibitem\{",src))==25 and src.count(r"\fig{")==5,"manuscript inventory")
    for label in ("1,273","10,382","2,491","32,508","89,968","19,866","9,648","7,168",
                  "58.47","11.92","7{,}914{,}250{,}729","597,058","292,600"):
        check(label in src,"missing quantity "+label)
    rows=read(ROOT/"hosts.json")
    ranks=read(ROOT/"radius.json")
    for r in rows:
        a=r["answer"]
        values=(r["m"],r["stats"]["n"],a["order"],r["gap_exponent"],len(a["nodes"]),
                a["tested"],len(r["refinement"]))
        check("&".join(f"{v:,}" for v in values)+r"\\" in src,"host row")
    check([sum(item["answer"]["order"] for item in data) for data in (rows,ranks)]==[2491,10382],
          "root checks")
    check(round(sum(z["cpu"] for z in read(ROOT/"hosts-cost.json")),2)==3.7,"graph timing")
    check(round(read(ROOT/"radius-cost.json")["cpu"],3)==.072,"order timing")
    interventions=read(ROOT/"law-intervention.json")
    alternatives={z["tag"]:z for z in interventions["rows"]}
    variants={z["tag"]:z for z in read(ROOT/"sparsity.json")["variant"]["cases"]}
    check(len(alternatives)==len(variants)==114,"missing intervention")
    summaries=read(TRIAL/"summary.json")
    groups=defaultdict(lambda:defaultdict(Counter))
    total=Counter()
    reasons=Counter()
    raw=[]
    for f in sorted(TRIAL.glob("*-*.json.gz")):
        body=gzip.decompress(f.read_bytes())
        d=json.loads(body)
        tag=d["tag"]
        check(f.name==tag+".json.gz" and sha256(body).hexdigest()==summaries["sha256"][tag],"digest")
        group=tag.rsplit("-",1)[0]
        z=d["results"]
        for name,rec in z.items():
            sizes=dict(at_eight=int(rec["at_eight"]),capped=int(rec["capped"]),
                       labels=len(rec["history"]),valid=int(rec["valid"]))
            groups[group][name].update(sizes)
            total.update(sizes)
        a=alternatives[tag]
        v=variants[tag]
        pred=z["final"]["predictions"][0]
        check(a["changed_labels"]==8 and a["first_input"]==pred["inputs"] and
              Fraction(a["restored_prediction"])==Fraction(pred["predicted"])==Fraction(v["chosen"]) and
              Fraction(a["changed_prediction"])==Fraction(v["alternative"])!=Fraction(v["chosen"]) and
              not a["changed_valid"] and a["restored_valid"]==z["final"]["valid"],"intervention")
        reasons[a["rejected"] or a["changed_order"]]+=1
        raw.append(read(ROOT/"law-costs"/(tag+".json")))
    check(reasons=={6:72,"nonassociative gluing":42},"intervention failures")
    check(total["labels"]==19866 and total["capped"]*8==9648,"diagnostic replay")
    check([groups[g]["direct"]["labels"] for g in FAMILIES]==[144,144,144,144,160,152],"cost by regime")
    for name,expect,budget in [("initial",0,888),("stage75",0,888),("stage76",96,768),
            ("formula",96,768),("final",96,768),("raw",48,816),("aligned160",96,768)]:
        count=sum((groups[g][name] for g in FAMILIES),Counter())
        check(count["labels"]==budget and count["valid"]==96 and count["at_eight"]==expect,name)
    raw.append(read(ROOT/"law-costs/policy.json"))
    check(round(sum(r["cpu"] for r in raw),2)==58.47 and round(sum(r["elapsed"] for r in raw))==1938,
          "evaluation timing")
    cost=read(ROOT/"law-cost.json")
    check(round(cost["cpu"],2)==11.92 and round(cost["elapsed"])==385,"training timing")
    check(len(read(ROOT/"laws/profiles.json")["items"])*10==1600 and
          len(read(ROOT/"laws/policies.json")["records"])*7==7168,"acquisition")
    policies=summaries["policy"]
    source=policies["regular"]
    check([mean(source[f"{s}-{k}"] for s in SEEDS) for k in (0,1024)]==[126.6,167] and
          source["smaller"]==166 and source["prior"]==237 and
          all(policies["reversal"][f"{s}-1024"]==0 for s in SEEDS),"policy numbers")
    prefix=read(ROOT/"law-overlap.json")["regular"]
    check(prefix["unseen"]==221 and prefix["fresh"]["prior"]==206 and
          mean(prefix["fresh"][f"{s}-1024"] for s in SEEDS)==141,"unseen rows")
    sparse=read(ROOT/"sparsity.json")["discrete"]+read(ROOT/"sparse-prefix.json")
    check([(z["measurements"],z["zero_residual"],z["survivors"]) for z in sparse]==
          [(8,1,1),(7,1,1),(6,1,1),(5,13,1),(4,4069,45)],"prefix search")
    check(all(z["represented"]==7914250729 and z["lookups"]==292600 and z["index"]==597058
              for z in sparse),"coverage")
    print("Checked 25 references by count, 5 figures by count, 7 host rows, 114 traces,")
    print("the 75-profile substitution, all reported panel totals and the measurement budget.")
    print("29,514 teacher calls in matched acquisition runs including capped replays.")


if __name__=="__main__":
    inspect()
