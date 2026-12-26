"""Make the access lab from unpriced numerical inputs and model parameters."""
from argparse import ArgumentParser
from fractions import Fraction as F
from pathlib import Path
import json

BASE=Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((BASE/"results"/(name+".json")).read_bytes())


def edge(v):
    return [str(v.numerator),str(v.denominator)]


def build():
    archive=read("read-store/inequalities")
    scale=archive["scale"]
    geometry={}
    tasks=[]
    for i,row in enumerate(read("measurement-model/batch")):
        g=row["geometry"]
        mu=F(g["real"])*(1<<g["bits"])
        allowed=mu*F(g["spec"]["tolerance"])
        limit=(mu+allowed).__floor__()
        geometry[row["task"]]=i
        tasks.append([row["task"],edge(scale*(limit-mu)/allowed),edge(scale*(limit+1-mu)/allowed)])
    values=read("read-store/observations")
    entries={(k,p):i for i,(k,p,x) in enumerate(values)}
    assert len(entries)==len(values)==3975 and len(tasks)==639
    history=[entries[k,p] for group in read("unpriced-sequence") for k,p in group]
    other=[entries[k,p] for k,p in read("unpriced/balanced")["inputs"]]
    assert len(set(history)&set(other))==345
    models=[]
    for i in [*(f"stage-{j}" for j in range(1,6)),"balanced"]:
        fit=read("read-order/"+i)
        table=read("read-memory/"+i)
        models.append(dict(single=fit["adaptive"],memory=table["program"],fixed=fit["static"]["prefix"],
                           samples=fit["samples"]))
    assert json.loads((BASE/"model/read-order.json").read_bytes())==models[4]["single"]
    cases=[]
    for x in read("read-memory/stage-5")["extra"]:
        rows=[history[i] for i in x["indices"]]
        assert len(rows)==2 and values[rows[0]][0]==values[rows[1]][0]
        assert all(values[i][2][2]==x["value"] for i in rows)
        cases.append(dict(rows=rows,best=x["minimum"],separate=x["one"]))
    return dict(records=[[geometry[k],p,x] for k,p,x in values],
                tasks=tasks,history=history,balanced=other,models=models,cases=cases[::-1],**archive)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    options=p.parse_args()
    out=BASE/"demo/reading/data.js"
    payload=("globalThis.ReadLabData="+json.dumps(build(),sort_keys=True,separators=(",",":"))+";\n").encode()
    if options.check:
        if out.read_bytes()!=payload:
            raise ValueError("access lab requires regeneration")
    elif not out.exists():
        with out.open("xb") as file:
            file.write(payload)
    elif out.read_bytes()!=payload:
        raise ValueError("refusing to overwrite changed lab data")
    print(len(payload),"bytes checked")
