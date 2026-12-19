"""Build residual gathers for measured masks, verify, time and summarize."""
import csv
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess

from algofoundry.evaluation import read
from algofoundry.grid import Grid,corners,from_faces

CXX=os.environ.get("CXX","c++")
FLAGS=["-std=c++17","-O3","-ffp-contract=off","-Wall","-Wextra","-pedantic"]
PLANS=["direct","frequency","dense","echo","exact"]


def encode(case):
    name,seed=case["name"],case["labels"]
    g=Grid(frozenset((tuple(a),tuple(b)) for a,b in case["bonds"]),case["source"])
    src,dst=g.labels(seed)
    t=g.matrix(name,seed)
    out=[name,t.n,t.m,len(t.edges),len(PLANS)]
    for label in PLANS:
        if label=="direct":
            selected=[]
        elif label=="exact":
            selected=case["certificate"]["selected"]
        else:
            key=label if label=="frequency" else "101-"+label
            selected=case["selections"][key]
        selected=sorted(map(tuple,selected))
        p=from_faces(g,selected,name,seed)
        if len(p["ops"])!=t.direct-len(selected):
            raise ValueError("bad cost")
        rows=[set() for _ in dst]
        for i,j,*_ in t.edges:
            rows[i].add(j)
        out.extend([label,len(selected)])
        for index,face in enumerate(selected):
            pair=sorted(src[v] for v in corners(face) if v in src)
            out.extend(pair)
            for v in corners(face):
                if v in dst:
                    row=rows[dst[v]]
                    for j in pair:
                        row.remove(j)
                    row.add(t.n+index)
        for row in rows:
            out.extend([len(row),*sorted(row)])
    return " ".join(map(str,out))+"\n"


def summarize(file):
    with file.open() as src:
        rows=list(csv.DictReader(src))
    by={}
    for row in rows:
        key=(row["region"],row["kernel"],row["plan"])
        by.setdefault(key,[]).append(row)
    summary={}
    for (region,k,plan),obs in by.items():
        if sorted(int(r["trial"]) for r in obs)!=list(range(1,12)):
            raise ValueError("missing trial")
        stats={kind:statistics.median(int(r[kind])/int(r["repeats"]) for r in obs)
               for kind in ("cpu_ns","wall_ns")}
        stats.update({q:int(obs[0][q]) for q in ("combines","scratch_bytes","edges")})
        summary.setdefault(region,{}).setdefault(k,{})[plan]=stats
    for region,kinds in summary.items():
        for typ,plans in kinds.items():
            for key,v in plans.items():
                v["cpu_speedup"]=plans["direct"]["cpu_ns"]/v["cpu_ns"]
                v["wall_speedup"]=plans["direct"]["wall_ns"]/v["wall_ns"]
    return summary


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=Path("build/bench"))
    parser.add_argument("--extended",action="store_true",help="fused top-8 and longer measurements")
    args=parser.parse_args()
    dest=args.out
    flags=FLAGS+(["-DAF_EXTENDED"] if args.extended else [])
    dest.mkdir(parents=True,exist_ok=True)
    cases=read(Path("results/locked/coast.jsonl.gz"))
    exe=Path("build/kernel_ext" if args.extended else "build/kernel")
    exe.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([CXX,*flags,"bench/kernel.cpp","-o",str(exe)],check=True)
    data="".join(encode(case) for case in cases)
    result=subprocess.run([str(exe)],input=data,capture_output=True,text=True,check=True)
    (dest/"samples.csv").write_text(result.stdout)
    report={"hardware":platform.machine(),"system":platform.system(),"flags":flags,
            "compiler":subprocess.check_output([CXX,"--version"],text=True).splitlines()[0],
            "data":summarize(dest/"samples.csv")}
    (dest/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    for name,measures in report["data"].items():
        print(name,[(k,round(d["echo"]["cpu_speedup"],3),round(d["exact"]["cpu_speedup"],3))
                    for k,d in measures.items()])


if __name__=="__main__":
    main()
