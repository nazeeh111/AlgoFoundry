"""Frozen test of a general state compiler with and without ordering."""
from collections import defaultdict
from hashlib import sha256
from io import StringIO
from pathlib import Path
from statistics import median
from time import perf_counter
import argparse
import csv
import os
import subprocess
from .edits import line
from algofoundry.compress import write
from algofoundry.edits import load
from algofoundry.selector import OPERATIONS,UNARIES
from algofoundry.edit_inputs import generator,tree,orient,FAMILIES

SEED="e173b47967e83979462b1283d25550f80ac7d0ef"


def prepare():
    f,u,a,b=load()
    yield line(OPERATIONS[f]+UNARIES[u]+(a,b))
    for name in ("path","binary","cayley","recursive","series","mixed"):
        rng=generator(SEED,"binary/"+name)
        if name in FAMILIES:
            n=65536
            edges=tree(name,n,rng)
        else:
            n=65535
            m=n//3
            edges=[(i-1,i) for i in range(1,m)]
            for i in range(m):
                edges.append((i,i+m))
                edges.append((i+m if name=="series" or rng.randrange(2) else i,i+2*m))
        parent,_=orient(edges,0)
        yield line([name,n,*parent])
        yield "4\n"
        for k in (2,8,32,128):
            yield line([k,64])
            for _ in range(64):
                yield line(rng.sample(range(1,n),k))


def summarize(text):
    groups=defaultdict(list)
    for r in csv.DictReader(StringIO(text)):
        if r["stage"]=="answers":
            continue
        x=int(r["cases"])*int(r["repeats"])
        groups[r["tag"],r["stage"],r["k"],r["method"]].append(
            (int(r["cpu_ns"])/x,int(r["elapsed_ns"])/x,int(r["payload"]),int(r["round"])))
    if len(groups)!=6*24:
        raise ValueError("missing group")
    s={}
    for (family,stage,k,method),rows in groups.items():
        cpu,wall,storage,rounds=zip(*rows)
        if len(set(storage))!=1 or sorted(rounds)!=list(range(9 if stage=="build" else 11)):
            raise ValueError("incomplete observation")
        d=s.setdefault(family,dict(query={},build={}))
        table=d["build"] if stage=="build" else d["query"].setdefault(k,{})
        table[method]=dict(cpu=median(cpu),wall=median(wall),bytes=storage[0])
    return s


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/timing-compiled"))
    folder=p.parse_args().out
    if folder.exists():
        raise ValueError("choose a fresh destination")
    exe=Path("build/bench-binary")
    exe.parent.mkdir(exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O3","-Wall","-Wextra","-pedantic",
                    "bench/binary.cpp","-o",str(exe)],check=True)
    start=perf_counter()
    data="".join(prepare())
    result=subprocess.run([str(exe)],input=data,text=True,capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr[-500:])
    elapsed=perf_counter()-start
    folder.mkdir(parents=True)
    with (folder/"binary.csv").open("x") as f:
        f.write(result.stdout)
    s=summarize(result.stdout)
    write(folder/"times.json",dict(seed=SEED,seconds=elapsed,digest=sha256(data.encode()).hexdigest(),summary=s))
    for tag,row in s.items():
        print(tag,"8 cuts", {name:round(v["cpu"]) for name,v in row["query"]["8"].items()})
