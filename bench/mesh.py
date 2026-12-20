"""Run interleaved measurements on three independently changing input arrays."""
from collections import defaultdict
from pathlib import Path
from statistics import median
from io import StringIO
import argparse
import csv
import gzip
import json
import os
import subprocess

PANELS=("110m-short","110m-long","50m-short","50m-long")
PLANS=("compiled","first","neighbor","leaf")


def payload(src):
    lines=[]
    for panel in PANELS:
        data=json.loads(gzip.decompress((src/(panel+".json.gz")).read_bytes()))
        edges={k:[] for k in PLANS}
        rows=[]
        for case in data:
            offset=len(rows)
            for row in case["adjacency"]:
                rows.append([len(row)]+[v+offset for v in row])
            for plan in PLANS:
                edges[plan].extend([[u+offset,v+offset] for u,v in case["solutions"][plan]["reuses"]])
        lines.append(f"{panel} {len(rows)}")
        lines.extend(" ".join(map(str,row)) for row in rows)
        for plan in PLANS:
            lines.append(f"{plan} {len(edges[plan])}")
            lines.extend(f"{u} {v}" for u,v in edges[plan])
    return "\n".join(lines)+"\n"


def summary(raw,plans=PLANS):
    records=defaultdict(list)
    for row in csv.DictReader(StringIO(raw)):
        records[row["panel"],int(row["width"]),row["plan"]].append(
            {k:int(v) for k,v in row.items() if k not in ("panel","plan")})
    if len(records)!=4*4*6:
        raise ValueError("panel coverage")
    summary={}
    for panel in PANELS:
        detail={}
        for width in (1,16,64,256):
            table={}
            for name in ("direct","direct-order")+plans:
                vals=records[panel,width,name]
                if len(vals)!=11 or sorted(x["round"] for x in vals)!=list(range(11)):
                    raise ValueError("missing measurements")
                if any(x["repeats"]<3 or x["cpu_ns"]<=0 or x["elapsed_ns"]<=0 for x in vals):
                    raise ValueError("invalid timing")
                meta={(x["cells"],x["pairs"],x["plan_bytes"]) for x in vals}
                (n,m,size),=meta
                table[name]=dict(cells=n,pairs=m,bytes=size,references=width*(3*n-2*(
                        25 if panel.startswith("110m") else 259)-2*m),
                    cpu_ns=median(x["cpu_ns"]/x["repeats"] for x in vals),
                    elapsed_ns=median(x["elapsed_ns"]/x["repeats"] for x in vals))
            for metric in ["cpu_ns","elapsed_ns"]:
                for stats in table.values():
                    stats[metric+"_ratio"]=table["direct"][metric]/stats[metric]
            detail[str(width)]=table
        summary[panel]=detail
    return summary


def verify(summary_data,src):
    scores=json.loads((src/"summary.json").read_bytes())
    for tag,detail in summary_data.items():
        for table in detail.values():
            for method,measure in table.items():
                stats=scores["panels"][tag]
                count=stats["direct"]-stats["methods"][method]["cost"] if method in PLANS else 0
                if measure["cells"]!=stats["cells"] or measure["pairs"]!=count:
                    raise ValueError("schedule mismatch")


def run(src,folder):
    if (folder/"rounds.csv").exists() or (folder/"summary.json").exists():
        raise ValueError("choose a new benchmark destination")
    exe=Path("build/mesh-kernel")
    exe.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O3","-ffp-contract=off",
                    "-Wall","-Wextra","-pedantic","bench/mesh.cpp","-o",str(exe)],check=True)
    result=subprocess.run([str(exe)],input=payload(src),text=True,capture_output=True,check=True)
    output=summary(result.stdout)
    verify(output,src)
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"rounds.csv").open("x") as f:
        f.write(result.stdout)
    with (folder/"summary.json").open("x") as f:
        json.dump(output,f,sort_keys=True,indent=2)
        f.write("\n")
    for tag,detail in output.items():
        for width,table in detail.items():
            print(tag,width,"direct vs ordered, compiled, earliest, neighbor, leaf",
                  *(round(table[k]["cpu_ns_ratio"],3) for k in ("direct-order",)+PLANS))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/mesh"))
    p.add_argument("--out",type=Path,default=Path("build/timing-mesh"))
    args=p.parse_args()
    run(args.src,args.out)
