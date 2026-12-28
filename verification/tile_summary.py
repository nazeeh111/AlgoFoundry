"""Read the sealed study without extraction. Report all comparisons and exact row reuse."""
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from pathlib import Path
from zipfile import ZipFile
import csv
import json
import runpy

here=Path(__file__).resolve().parent
lock=runpy.run_path(str(here.parent/"tools/tile_lock.py"))
ids=runpy.run_path(str(here/"tile_identity.py"))
check=ids["check"]


def emit(path,raw):
    if not path.exists():
        with path.open("xb") as f:
            f.write(raw)
    check(path.read_bytes()==raw,"different "+path.name)


def inspect():
    folder=Path("results/tiles")
    seed=lock["registered"]()
    with ZipFile(folder/"study.zip") as z:
        def doc(name):
            return json.loads(z.read(name+".json"))
        report=doc("report")
        ledger=doc("checked")
        result=doc("verdict")
        refs=doc("certificate")
        identity=doc("overlap")
        check(report["seed"]==seed==refs["seed"]==result["seed"] and
              report["source"]==ids["token"](ledger) and
              result["summary"]==ids["token"](report) and
              result["identity"]==ids["token"](identity) and
              result["decisions"]==report["decisions"],"different experiment")
        old,groups=ids["index"](rows for _,_,_,rows,_,_ in ids["data"]())
        check(len(groups)==164,"history")
        repeated,locations={},{}
        for key,h in refs["registry"]:
            group=doc("catalog/"+key)
            check(ids["token"](group)==h,"source")
            for j,r in enumerate(group["rows"]):
                token=ids["signature"](r)
                where=[key,j]
                locations.setdefault(token,[]).append(where)
                if token in old:
                    repeated.setdefault(token,[]).append(where)
        twice=[v for v in locations.values() if len(v)>1]
        check(sum(map(len,repeated.values()))==identity["overlap"]["history"]["repeated_rows"] and
              len(locations)==identity["distinct_rows"],"overlap accounting")
        contaminated=sorted({k for group in [*repeated.values(),*twice] for k,j in group})
        costs={}
        for name,commitment in ledger["traces"].items():
            d=doc("logs/"+name)
            check(ids["token"](d)==commitment,"trajectory")
            costs[name]={g:len(m["path"]) for g,m in d["groups"].items()}
            check(all(ledger["groups"][g][name]["price"]==v for g,v in costs[name].items()),
                  "charged purchases")
        clean={}
        for fam in ("rotor","cross"):
            use=[g for g in ledger["groups"] if g.startswith(fam+"-") and g not in contaminated]
            clean[fam]=dict(n=len(use),costs={a:sum(v[g] for g in use) for a,v in costs.items()})
        check(sum(sum(c.values()) for c in costs.values())==result["prices"],"overall cost")
    csvfile=StringIO()
    rows=csv.writer(csvfile,lineterminator="\n")
    rows.writerow(["group","opponent","measure","pairs","learned","opponent_cost","saving",
                   "wins","ties","losses","tail","passed"])
    for tag,block in report["groups"].items():
        values=block["actors"]
        def metric(a,k):
            return values[a]["price"] if k=="price" else values[a]["curve"][2][0]
        for actor,entries in block["comparisons"].items():
            for name,data in entries.items():
                ours,theirs=metric("learned",name),metric(actor,name)
                check(theirs-ours==data["saved"],"paired endpoints")
                p=Fraction(data["numerator"],data["denominator"])
                n,w,l=data["pairs"],data["wins"],data["losses"]
                rows.writerow([tag,actor,name,n,ours,theirs,theirs-ours,w,n-l-w,l,str(p),
                               int(theirs>ours and 20*p<1)])
    check(len(csvfile.getvalue().splitlines())==result["comparisons"]+1,"comparison count")
    emit(folder/"comparisons.csv",csvfile.getvalue().encode())
    payload=dict(seed=seed,archive=sha256((folder/"study.zip").read_bytes()).hexdigest(),
                 reused=sorted(v for group in repeated.values() for v in group),
                 duplicates=twice,excluded_batches=contaminated,retained=clean)
    emit(folder/"overlap.json",(json.dumps(payload,sort_keys=True,indent=2)+"\n").encode())
    print("overlap",payload["reused"],twice,contaminated)
    for fam,info in clean.items():
        print("post-study",fam,info["n"],sorted((v,k) for k,v in info["costs"].items()))
    print(result)


if __name__=="__main__":
    inspect()
