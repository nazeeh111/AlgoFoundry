"""Emit input geometry and the starting binary log. Exclude all other answers."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path


def extract(root):
    def load(filename):
        return json.loads((root/filename).read_bytes())
    refs=load("correction/references.json")
    source=load("influence/full/combined.json")["source"]
    log=load("influence/short/combined.json")
    result=[]
    for ref,k,n,rows in zip(refs,source,log["first"],log["traces"],strict=True):
        if ref["key"]!=k:
            raise ValueError("source order")
        doc=ref["proof"]
        detail={s:doc[s] for s in ("spec","bits","row","dual","real","inactive")}
        bound=F(doc["real"])*(1+F(doc["spec"]["tolerance"]))*(1<<doc["bits"])
        observed=[[r["path"],r["cost"]<=bound] for r in rows[:n]]
        result.append(dict(task=k,geometry=detail,observed=observed))
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    with args.out.open("x") as f:
        json.dump(extract(args.source),f,separators=(",",":"),sort_keys=True)
        f.write("\n")
