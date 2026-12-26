"""Compile the retained measurements and the shorter lower witness for a browser.

Only integer prefix features and charged terminal costs cross this boundary.
The page independently constructs policy regions and checks audit inequalities.
"""
from pathlib import Path
from argparse import ArgumentParser
import json
import runpy

checker=runpy.run_path(str(Path(__file__).resolve().parents[1]/"verification/minimum_log.py"))
check=checker["check"]


def encode(p):
    return int("1"+"".join(map(str,p)),2)


def build(root):
    cases,groups=checker["load"](root/"retained.json")
    upper,required,optima,winner=checker["certify"](cases,groups)
    data=json.loads((root/"shorter.json").read_bytes())
    proof=checker["lower_bound"](data,cases,required,optima,winner)
    check(proof["additional_needed"]+upper["on_winners"]==upper["labels"],"lower bound")
    names=list(cases)
    rows=[]
    for k,t in cases.items():
        bound=t.opt+t.budget
        features=[[encode(p),f[9],f[5]] for p,f in sorted(t.features.items())]
        observed=[[encode(p),str(v["cost"])] for p,v in t.seen.items() if p in t.start]
        audit=[[encode(p),str(v["cost"])] for p,v in t.seen.items() if p not in t.start]
        rows.append(dict(task=k,depth=t.h,cap=str(bound.numerator//bound.denominator),
                         prefixes=features,trials=observed,extra=audit))
    tests=[[x,y,names.index(key),w] for x,y,key,w in data["multipliers"]]
    examples=[]
    for r in json.loads((root/"indispensable.json").read_bytes())["others"]:
        examples.append([names.index(r["task"]),int("1"+r["path"],2),names.index(r["excluded"]),
                         r["x"],r["y"]])
    return dict(cases=rows,rivals=tests,price=data["capacity"],examples=examples)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/minimum-log"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    record=build(args.root)
    payload=json.dumps(record,separators=(",",":"),sort_keys=True,allow_nan=False)
    text="globalThis.evidenceData="+payload+";\n"
    if args.out.exists():
        check(text==args.out.read_text(),"data already exists and differs")
    else:
        with args.out.open("x") as fp:
            fp.write(text)
    print(len(record["cases"]),"tasks",len(text),"bytes")
