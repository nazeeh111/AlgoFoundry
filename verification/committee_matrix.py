"""Replay every frozen rule on all historical batches using their original labels."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
from pathlib import Path
from subprocess import run
import json
import runpy

v=runpy.run_path(str(Path(__file__).with_name("committee_inputs.py")))
check=v["check"]
base=Path("results/committee")


def read(p):
    return json.loads(p.read_bytes())


def matrix(lessons,executable):
    source=sha256(lessons).hexdigest()
    ids=[int(l.split()[-1]) for l in lessons.splitlines() if l[:1].isalpha()]
    check(len(ids)==164,"history size")
    laws={"zero":[]}
    references={}
    metadata={}
    def record(name):
        d=read(base/(name+".json"))
        checkrow=read(base/(name+"-check.json"))
        clock=read(base/(name+"-clock.json"))
        h=sha256((base/(name+".json")).read_bytes()).hexdigest()
        check(checkrow["mode"]==name and checkrow["source"]==clock["summary"]==h,"training identity")
        check(checkrow.get("original",checkrow["observations"])==source,"exposure data")
        items=d["stages"]
        check([r["terms"] for r in checkrow["stages"]]==[r["weights"] for r in items],"weights")
        size=sum(len(r["episodes"])*len(r["trials"]) for r in items)
        check(size==checkrow["checks"],"exposure count")
        metadata[name]=dict(source=h,prices=size,candidates=sum(len(r["trials"]) for r in items),
                            simulated=sum(sum(z[3]) for r in items for z in r["trials"]))
        return items
    history=record("growing")
    for j,item in enumerate(history,1):
        name=f"update-{j}"
        laws[name]=item["weights"]
        references[name]=[item]
    check(laws["update-7"]==read(Path("model/committee.json")),"deployment")
    solo=record("fresh")
    check(all(r["weights"]==laws["update-1"] for r in solo),"fresh rules")
    references["update-1"]+=solo
    for name in ("linear","mixed","permuted"):
        item=record(name)[-1]
        laws[name]=item["weights"]
        if name!="permuted":
            references[name]=[item]
    laws["remove-products"]=[term for term in laws["update-7"] if term[0]==0]
    laws["trial-order"]=[[0,j,w] for j,w in enumerate(read(Path("model/trial-order.json"))) if w]
    text=StringIO()
    print(len(laws),file=text)
    for z in laws.values():
        print(0,6,len(z),*(x for t in z for x in t),file=text)
    job=run([str(executable.resolve())],input=lessons+text.getvalue().encode(),stdout=-1,check=True)
    data={k:[] for k in laws}
    for i,line in zip(range(len(ids)),job.stdout.splitlines(),strict=True):
        j,n,*charges=map(int,line.split())
        check(i==j and n>0,"missing episode")
        for k,w in zip(laws,charges,strict=True):
            check(w>0,"empty trajectory")
            data[k].append(w)
    for name,stages in references.items():
        for r in stages:
            actual=[data[name][i] for i in r["episodes"]]
            check(actual==r["trials"][r["trial"]][3],"changed charge "+name)
    total={k:sum(vs) for k,vs in data.items()}
    columns={k:[sum(z for i,z in zip(ids,vs) if i==j) for j in range(7)] for k,vs in data.items()}
    check(all(sum(col)==total[k] for k,col in columns.items()),"wrong column charges")
    return dict(exposures=metadata,original=source,stage=ids,laws=laws,costs=data,total=total,
                groups=columns,order=read(base/"growing.json")["sources"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--executable",required=True,type=Path)
    p.add_argument("--out",type=Path,default=base/"historical.json")
    a=p.parse_args()
    table=matrix(v["reconstruct"](),a.executable)
    payload=(json.dumps(table,separators=(",",":"),sort_keys=True)+"\n").encode()
    if not a.out.exists():
        with a.out.open("xb") as f:
            f.write(payload)
    check(a.out.read_bytes()==payload,"different historical replay")
    for key,total in table["total"].items():
        print(key,total,table["groups"][key])
