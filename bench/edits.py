"""Native sparse change tests. Banned edges are child IDs in a rooted tree."""
from collections import defaultdict,Counter
from hashlib import sha256
from itertools import combinations
from io import StringIO
from pathlib import Path
from statistics import median
from time import perf_counter
import argparse
import csv
import gzip
import json
import os
import subprocess
import sys

from algofoundry.compress import write
from algofoundry.edit_inputs import benchmark,orient
from algofoundry.edit_trial import SEED
from algofoundry.edits import load
from algofoundry.selector import OPERATIONS,UNARIES

EXE=Path("build/edits-trial")
TAGS=("110m-short","110m-long","50m-short","50m-long")


def build():
    EXE.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O3","-Wall","-Wextra","-pedantic",
                    "bench/edits.cpp","-o",str(EXE)],check=True)


def line(values):
    return " ".join(map(str,values))+"\n"


def invoke(kind,lines):
    f,u,a,b=load()
    data=line(OPERATIONS[f]+UNARIES[u]+(a,b))+"".join(lines)
    result=subprocess.run([str(EXE),kind],input=data,capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(f"native {kind} failed ({result.returncode}): {result.stderr[-1000:]}")
    return result.stdout,sha256(data.encode()).hexdigest()


def meshes():
    # Native code takes the array of tree parents. Keep the original pair
    # associated with each child for inspecting concrete interactions.
    for tag in TAGS:
        source=Path("results/mesh",tag+".json.gz")
        for item in json.loads(gzip.decompress(source.read_bytes())):
            g=item["adjacency"]
            edges=[(u,v) for u,ns in enumerate(g) for v in ns if u<v]
            p,children=orient(edges,0)
            physical=[None]*len(g)
            for edge,v in zip(edges,children,strict=True):
                physical[v]=edge
            yield (tag+"-"+str(item["id"]),p,item["minimum"],item["direct"],physical)


def mesh_test(dest):
    records=list(meshes())
    text,stamp=invoke("mesh",[line([tag,len(p),*p]) for tag,p,*_ in records])
    rows={}
    hist=Counter()
    extremes={}
    totals=Counter()
    for rec,reply in zip(records,text.splitlines(),strict=True):
        name,p,minimum,direct,ids=rec
        tag,base,word=reply.split()
        if name!=tag or int(base)!=direct-minimum:
            raise ValueError("unrestricted optimum")
        n=len(p)
        if len(word)!=n*(n-1)//2:
            raise ValueError("incorrect response size")
        rows[tag]=word
        totals["graphs"]+=1
        totals["single"]+=n-1
        totals["both"]+=(n-1)*(n-2)//2
        for k,(u,v) in enumerate(combinations(range(1,n),2),n-1):
            a,b,c=int(word[u-1]),int(word[v-1]),int(word[k])
            if not max(a,b)<=c<=min(a,b)+1:
                raise ValueError("inconsistent loss")
            hist[min(a,b),max(a,b),c]+=1
            delta=c-a-b
            if delta and (delta not in extremes or n<extremes[delta]["n"]):
                extremes[delta]=dict(tag=tag,n=n,cuts=[u,v],physical=[ids[u],ids[v]],before=minimum,after=minimum+c)
    result=dict(digest=stamp,totals=dict(totals),histogram={"".join(map(str,k)):v for k,v in hist.items()},
                examples={str(z):v for z,v in extremes.items()},answers=rows)
    write(dest/"mesh-edits.json",result)
    print(dict(totals),result["histogram"],extremes,flush=True)


def prepare():
    for tag,p,pools in benchmark(SEED):
        yield line([tag,len(p),*p])
        yield line([len(pools)])
        for k,batch in pools:
            yield line([k,len(batch)])
            for cuts in batch:
                yield line(cuts)


def summarize(text):
    groups=defaultdict(list)
    keys=set()
    for r in csv.DictReader(StringIO(text)):
        if r["stage"]=="answers":
            continue
        key=(r["tag"],r["stage"],r["method"],r["k"])
        entry=(*key,int(r["round"]))
        if entry in keys:
            raise ValueError("duplicate timing")
        keys.add(entry)
        count=int(r["cases"])*int(r["repeats"])
        groups[key].append((int(r["cpu_ns"])/count,int(r["elapsed_ns"])/count,int(r["payload"])))
    result={}
    for (tag,stage,method,k),rows in sorted(groups.items()):
        if len(rows)!=(9 if stage=="build" else 11):
            raise ValueError("missing rounds")
        cpu,wall,sizes=zip(*rows)
        size,=set(sizes)
        if stage=="query" and median(cpu)<=0:
            raise ValueError("insufficient timing resolution")
        output=result.setdefault(tag,dict(build={},query={}))
        block=output["build"] if stage=="build" else output["query"].setdefault(k,{})
        block[method]=dict(cpu=median(cpu),wall=median(wall),bytes=size)
    if len(result)!=18 or len(keys)!=3816:
        raise ValueError("incorrect timing coverage")
    return result


def speed(dest):
    start=perf_counter()
    raw,stamp=invoke("speed",prepare())
    if (dest/"edits.csv").exists():
        raise FileExistsError("choose a fresh destination")
    with (dest/"edits.csv").open("x") as f:
        f.write(raw)
    measured=summarize(raw)
    write(dest/"times.json",dict(seconds=perf_counter()-start,seed=SEED,digest=stamp,summary=measured))
    for k,stats in measured.items():
        if k.endswith("-65536"):
            print(k,"8 cuts, ns", {s:round(m["cpu"]) for s,m in stats["query"]["8"].items()})


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/edit-measurements"))
    p.add_argument("--mode",choices=("mesh","speed","both"),default="both")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    if args.mode!="mesh" and any((args.out/name).exists() for name in ("edits.csv","times.json")):
        sys.exit("choose a fresh timing destination")
    build()
    if args.mode!="speed":
        mesh_test(args.out)
    if args.mode!="mesh":
        speed(args.out)
