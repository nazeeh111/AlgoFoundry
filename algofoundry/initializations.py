"""Evaluate every possible first hidden partition, independent of fitting."""
from collections import Counter
from itertools import product
from pathlib import Path
import argparse
import json
import numpy as np

from .aggregate import CODES,all_outputs,complete,shapes
from .compress import write
from .second import census,hidden_index
from .sharing import projection

ENCODERS=list(product(range(2),range(6),range(4)))


def table():
    scores=np.zeros((48,len(CODES)),dtype=np.int64)
    totals=Counter()
    index=[projection(*c.tolist()) for c in CODES]
    probes={}
    for n,form,tree in shapes():
        full,fields=all_outputs(n,complete(n,tree))
        responses=full[:,index]
        cache={}
        for i,z in enumerate(ENCODERS):
            h=fields[:,hidden_index((*z,0,0,0,0,0))]
            keys=[(j.bit_count(),*x) for j,x in enumerate(h.tolist())]
            _,(pairs,values)=census(keys,responses,cache)
            totals[i]+=pairs
            scores[i]+=values
            if n==2:
                for x,y in ((1,2),(15,30),(3,6),(3,10)):
                    if keys[x]==keys[y] and responses[x,206]!=responses[y,206]:
                        probes.setdefault(i,[x,y])
    result=[]
    for i,row in enumerate(scores):
        winners=np.flatnonzero(row==row.max())
        nonzero=np.flatnonzero(row>0)
        result.append(dict(encoder=ENCODERS[i],eligible=totals[i],score=int(row.max()),
                      winners=winners.tolist(),positive=nonzero.tolist(),witness=probes.get(i)))
    return result


def verify_controls(root):
    records=json.loads((root/"second/charges.json").read_bytes())
    data=json.loads((root/"second/scores.json").read_bytes())["by_seed"]
    first=json.loads((root/"contrast/learn.json").read_bytes())
    starter=[]
    for item in first:
        seed=str(item["versions"][0]["seed"])
        values=[]
        for tag in ("hidden","answer","roles","runner"):
            scores=data[seed]["repeat" if tag=="runner" else tag]["scores"]
            level=sorted(set(scores))[-2 if tag=="runner" else -1]
            values.append([i for i,k in enumerate(scores) if k==level])
            if records[seed][tag]!=records[seed]["hidden"]:
                raise ValueError("target trajectory differs")
        if len(values[0])!=32 or any(a!=values[0] for a in values[1:]):
            raise ValueError("distinct program set")
        starter.append(dict(seed=int(seed),initial=item["versions"][0]["code"][:3],
                            transferred=records[seed]["initial"]["exact"]))
    return dict(winners=values[0],initial=starter)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,default=Path("build/initializations.json"))
    a=p.parse_args()
    rows=table()
    controls=verify_controls(a.root)
    print("program 206",CODES[206].tolist(),"witnesses",Counter(str(x["witness"]) for x in rows))
    for k in ["winners","positive"]:
        print(k,[r["encoder"] for r in rows if r[k] and all(tuple(CODES[i,1:3]) in ((1,2),(3,2)) for i in r[k])])
    print(controls["initial"])
    a.out.parent.mkdir(parents=True,exist_ok=True)
    write(a.out,dict(rows=rows,controls=controls))
