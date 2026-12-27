"""Check reset query histories and the all-label fits in independent code."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
v = runpy.run_path(str(Path(__file__).with_name("center_fit.py")))
c = v["c"]
read,raw,check,token = (v[k] for k in ("read","raw","check","token"))


def validate(root):
    audit = read(root/"check.json")
    doc = read(root/"budget.json")
    clock = read(root/"budget-time.json")
    rows = read(root/"traces.json")
    check(audit["inputs"]==doc["inputs"] and token(rows)==doc["traces"]==audit["traces"]
          and token(doc)==clock["check"],"stale control")
    prices = [v["measure"](r,*c["proof"](r["key"])) for r in rows]
    check(token(prices)==audit["price_table"],"physical observations")
    stages = []
    running = set()
    for cold,all_rows,target in zip(doc["reset"],doc["full"],audit["training"]["conditional"],strict=True):
        n = target["n"]
        known = [{} for _ in range(n)]
        a = v["replay"](cold,"conditional",rows[:n],prices[:n],known)
        labels = [{j:p>r["limit"] for j,p in enumerate(table)}
                  for r,table in zip(rows[:n],prices[:n],strict=True)]
        b = v["replay"](all_rows,"conditional",rows[:n],prices[:n],labels)
        check(a["weights"]==b["weights"]==target["weights"] and a["minimum"]==
              b["minimum"]==target["minimum"] and not b["new"],"path dependence")
        running.update((i,j) for i,page in enumerate(known) for j in page)
        stages.append(dict(n=n,reset=a["observed"],new=target["new"],cache=target["observed"],
                           available=b["observed"],unique_reset=len(running)))
        print(stages[-1],flush=True)
    return stages


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=validate(args.root)
    with args.out.open("xb") as f:
        f.write(raw(result))
