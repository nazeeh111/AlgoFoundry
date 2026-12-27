"""Recreate the labelled, anonymous training stream without the production compiler."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from io import StringIO
import runpy

orig=runpy.run_path(str(Path(__file__).with_name("order_panel.py")))
q=orig["q"]
p=q["p"]
read=orig["read"]
check=orig["check"]
DIMENSIONS=("mean","largest","smallest","spread")


def data():
    base=Path("results/experiment-order")
    _,records,_=orig["source"](base)
    for z,(k,rows,truth) in enumerate(records):
        level=0 if z<18 else 1 if z<36 else 2 if z<52 else 3
        yield "numerical",k,level,rows,truth,"pilot/"+k
    for part in ("pilot","study"):
        doc=read(base/(part+".json"))
        audit=read(base/(part+"-proof.json"))
        seed=doc["experiments"]["registry"]["seed"]
        check(seed==("development" if part=="pilot" else (base/"seed.txt").read_text().strip()),"seed")
        for name,record in sorted(doc["inputs"].items()):
            check(orig["digest"](record)==audit["groups"][name]["digest"],"unverified data")
            rows=record["traces"]
            truth=[[cost["pay"][z]>cost["limit"] for z in row["programs"]]
                   for cost,row in zip(record["calibration"],rows,strict=True)]
            yield part,name,4 if part=="pilot" else 5 if name.endswith("pm25") else 6,rows,truth,seed+"/"+name


def make(rows,truth,seed):
    offered=[(i,j) for i,l in enumerate(truth) for j in range(len(l))]
    keys=sorted(offered,key=lambda k:(sha256((seed+"/tie/%d/%d"%k).encode()).digest(),k))
    ranks={k:i for i,k in enumerate(keys)}
    number={k:i for i,k in enumerate(offered)}
    fixed=[q["compute"](r) for r in rows]
    x=[[ranks[i,j],*fixed[i][j]] for i,j in offered]
    width=rows[0]["unit"]
    ticks=[]
    for chart in (0,1):
        boundary=sorted({0}|{t+1 for row in rows for t,_,_ in row["ranges"][chart]})
        check(boundary[-1]==2*width+1,"cover")
        for l,u in zip(boundary,boundary[1:]):
            t=sorted((l,u-1,width))[1]
            ticks.append((abs(t-width),chart,t))
    programs={}
    for _,g,t in sorted(ticks):
        words=[]
        for i,row in enumerate(rows):
            _,a,b=next(span for span in row["ranges"][g] if t<=span[0])
            words.extend((number[i,a],number[i,b]))
        programs[tuple(words)]=True
    n=len(rows)
    choices=[]
    for j,f in enumerate(DIMENSIONS):
        values=[z["features"][f] for z in rows]
        for c in sorted(set(values))[:-1]:
            m=sum(y<=c for y in values)
            mask=sum(1<<i for i,v in enumerate(values) if v<=c)
            choices.append((abs(n-2*m),j,m,mask))
    splits=[code[-1] for code in sorted(choices)]
    return x,list(programs),splits,[int(truth[i][j]) for i,j in offered]


def reconstruct():
    episodes=list(data())
    check(len(episodes)==164,"length")
    stream=StringIO()
    print(len(episodes),file=stream)
    for part,k,level,rows,truth,seed in episodes:
        x,arms,splits,answers=make(rows,truth,seed)
        print(part,k,level,file=stream)
        print(len(rows),len(x),len(arms),len(splits),file=stream)
        for r in x+arms:
            print(*r,file=stream)
        for j in splits:
            print(j,file=stream)
        print(*answers,file=stream)
    return stream.getvalue().encode()


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    a=parser.parse_args()
    content=reconstruct()
    print(len(content),sha256(content).hexdigest())
    if not a.path.exists():
        with a.path.open("xb") as f:
            f.write(content)
    check(content==a.path.read_bytes(),"different numerical inputs")
