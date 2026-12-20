"""Export small real inputs, frozen weights and the cyclic counterexample."""
import json
import gzip
from pathlib import Path
from algofoundry.evaluation import read,PRIMARY
from algofoundry.splits import WINDOWS
from algofoundry.grid import Grid,neighbors
from algofoundry.specialize import load_table
from algofoundry.experiment import digest
from algofoundry.core import ROOT
from algofoundry.grow import materialize


def export(case):
    edges=frozenset((tuple(a),tuple(b)) for a,b in case["bonds"])
    g=Grid(edges,case["source"])
    vertices=sorted(set().union(*edges))
    w,h=28,20
    if case["name"] not in WINDOWS:
        w,h=(max(p[i] for p in vertices)+1 for i in range(2))
    idx=lambda p:p[1]*w+p[0]
    order=[w*h+i for i in range(w*h)]
    src,dst=g.labels(case["labels"])
    for p,k in {**src,**dst}.items():
        order[idx(p)]=k
    full=Grid.from_pixels(vertices,g.source)
    return {"name":case["name"],"source":case["source"],"width":w,"height":h,
            "sites":sorted(map(idx,vertices)), "order":order,
            "blocked":[[idx(p),idx(q)] for p,q in sorted(full.bonds-g.bonds)],
            "expected":dict(direct=case["direct"],minimum=case["optimum"],
                trace={phase:[idx(v) for v in case["selections"]["101-"+phase]]
                       for phase in ("start","dense","echo")})}


def main():
    out=ROOT/"demo"
    data={"policies":{},"examples":[]}
    for tag in ["start","dense","sparse","echo"]:
        p=PRIMARY/(tag+".af")
        data["policies"][tag]={"weights":list(map(float,p.read_text().split()[1:])),
              "reference":json.loads((PRIMARY/(tag+".table.json")).read_text()),"sha":digest(p)}
    source=ROOT/"results/locked"
    coasts={r["name"]:r for r in read(source/"coast.jsonl.gz")}
    for key in ["japan","aegean","norway","britain","indonesia","baltic","gulf","adriatic"]:
        data["examples"].append(export(coasts[key]))
    for f in ["pores","bonds"]:
        data["examples"].append(export(read(source/(f+".jsonl.gz"))[0]))
    data["obstruction"]=json.loads((ROOT/"results/cycles/obstruction.json").read_text())
    data["teachers"]=json.loads((ROOT/"results/composition/teaching.json").read_text())["teachers"]
    source=ROOT/"results/growth"
    initial=json.loads((source/"source.json").read_bytes())["initial_ids"]
    path=json.loads((source/"active.json").read_bytes())
    data["growth"]=[dict(k=0,selected=materialize(initial[0]),remaining=len(initial))]
    for step in path[:2]:
        data["growth"].append({k:step[k] for k in ("k","selected","remaining")})
    records=json.loads((ROOT/"results/twins/examples.json").read_bytes())["instances"]
    heads=json.loads((ROOT/"results/selector/learn.json").read_bytes())[0]["versions"]
    data["selector"]=dict(stages=heads,ids=initial,filters=[
        {name:r[name] for name in ("spec","program","taps")} for r in records])
    data["fold"]={name:json.loads((ROOT/("model/"+name+".json")).read_bytes())
                  for name in ("fold","parity-control")}
    data["fold"]["path"]=json.loads((ROOT/"examples/five.json").read_bytes())
    small=json.loads((ROOT/"results/mini/rounds.json").read_bytes())["runs"]["101"]
    data["comparison"]=[small[part]["versions"][-1] for part in ("first","second")]
    lakes=json.loads(gzip.decompress((ROOT/"results/mesh/110m-short.json.gz").read_bytes()))
    data["edits"]=dict(weights=[json.loads((ROOT/f"model/{k}.json").read_bytes())
                                for k in ("edits","second-edits")],lakes=[])
    for index,examples in [(21,[[0,1],[1,2]]),(14,[[0,2],[1,3]]),(15,[[0,3],[1,3]]),
                           (1,[[0,1],[1,2]])]:
        record=lakes[index]
        assert record["id"]==index
        data["edits"]["lakes"].append(dict(examples=examples,**{k:record[k] for k in
                                         ("id","name","places","vertices","faces","adjacency")}))
    js="const experiment="+json.dumps(data,separators=(",",":"))+";\n"
    js+='if(typeof module!=="undefined"&&module.exports)module.exports=experiment;\n'
    (out/"data.js").write_text(js)


if __name__=="__main__":
    main()
