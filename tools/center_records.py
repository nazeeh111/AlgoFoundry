"""Join or separate the per-problem records without using a training module."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import math


def check(test,message):
    if not test:
        raise ValueError(message)


def raw(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def read(p):
    return json.loads(p.read_bytes())


def emit(p,row):
    data = raw(row)+b"\n"
    if not p.exists():
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open("xb") as stream:
            stream.write(data)
    check(p.read_bytes()==data,"different file "+str(p))


def convert(base,work,method):
    keys = [r["key"] for r in read(base/"inputs.json")]
    check(len(keys)==len(set(keys))==816 and all(k and k[0]!="." and
          Path(k).name==k for k in keys),"unexpected key list")
    parts = ("traces","times")
    rows = []
    for name in parts:
        target = base/(name+".json")
        root = work/name
        if method=="unpack":
            block = read(target)
            for tag,item in zip(keys,block,strict=True):
                emit(root/(tag+".json"),item)
        else:
            check({p.stem for p in root.glob("*.json")}==set(keys),"inventory")
            block = [read(root/(k+".json")) for k in keys]
            if method=="pack":
                emit(target,block)
            elif name=="traces":
                check(read(target)==block,"trace alignment")
        rows.append(block)
    cpu,wall,cells = [],[],0
    for k,t,d in zip(keys,*rows,strict=True):
        check(k==t["key"] and d["receipt"]==sha256(raw(t)).hexdigest(),"timing signature")
        a,b = d["work"]["cpu"],d["work"]["wall"]
        check(all(math.isfinite(x) and x>=0 for x in (a,b)),"negative timing")
        cpu.append(a)
        wall.append(b)
        cells += sum(t["cells"])
    print(len(keys),"tasks",cells,"cells",
          round(math.fsum(cpu),5),"CPU seconds",round(math.fsum(wall),2),"wall seconds")


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("method",choices=("pack","unpack","compare"))
    p.add_argument("--base",type=Path,default=Path("results/centering"))
    p.add_argument("--work",type=Path,required=True)
    a=p.parse_args()
    convert(a.base,a.work,a.method)
