"""Vary physical row layout and traversal while preserving the exact selected edges."""
from pathlib import Path
from random import Random
import argparse
import gzip
import json
import os
import subprocess

from .mesh import PANELS,summary,verify

PLANS=("compiled","minimum","backwards","shuffled")
LAYOUTS=("original","packed","blocked")


def reindex(records,mode):
    rows=[]
    matches=[]
    local=[]
    for item in records:
        first=len(rows)
        for ns in item["adjacency"]:
            rows.append([v+first for v in ns])
        selected=[(first+a,first+b) for a,b in item["solutions"]["compiled"]["reuses"]]
        matches.extend(selected)
        paired=[v for pair in selected for v in pair]
        local.extend(paired+sorted(set(range(first,len(rows)))-set(paired)))
    paired=[v for e in matches for v in e]
    direct=list(range(len(rows)))
    ids=dict(original=direct,packed=paired+sorted(set(direct)-set(paired)),blocked=local)[mode]
    if sorted(ids)!=direct:
        raise ValueError("layout is not a permutation")
    slot=[None]*len(rows)
    for i,u in enumerate(ids):
        slot[u]=i
    updated=[[slot[v] for v in rows[u]] for u in ids]
    if any(rows[u]!=[ids[v] for v in updated[slot[u]]] for u in direct):
        raise ValueError("changed an input row")
    random_order=list(matches)
    Random(386995).shuffle(random_order)
    variants=dict(compiled=matches,minimum=sorted(matches),backwards=matches[::-1],shuffled=random_order)
    plans={k:[(slot[a],slot[b]) for a,b in p] for k,p in variants.items()}
    for pairs in plans.values():
        if sorted((ids[u],ids[v]) for u,v in pairs)!=sorted(matches):
            raise ValueError("changed a selected edge")
    return slot,updated,plans


def payload(src,mode):
    out=[]
    for panel in PANELS:
        records=json.loads(gzip.decompress((src/(panel+".json.gz")).read_bytes()))
        slot,rows,plans=reindex(records,mode)
        out.extend([f"{panel} {len(slot)}"," ".join(map(str,slot))])
        out.extend(" ".join(map(str,[len(row),*row])) for row in rows)
        for key in PLANS:
            out.append(f"{key} {len(plans[key])}")
            out.extend(f"{u} {v}" for u,v in plans[key])
    return "\n".join(out)+"\n"


def audit(s,src):
    # These are permutations of one matching. Each must have the compiled
    # count, independent of the original neighbor and earliest baselines.
    verify({tag:{w:{k:v for k,v in table.items() if k in ("compiled","direct","direct-order")}
                for w,table in panel.items()} for tag,panel in s.items()},src)
    for table in s.values():
        for measures in table.values():
            for k in PLANS:
                for key in ("cells","pairs","bytes","references"):
                    if measures[k][key]!=measures["compiled"][key]:
                        raise ValueError("schedule comparison changed arithmetic")


def run(src,dest):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("use a new results directory")
    exe=Path("build/layout-kernel")
    exe.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O3","-ffp-contract=off",
                    "-Wall","-Wextra","-pedantic","bench/mesh.cpp","-o",str(exe)],check=True)
    data={}
    dest.mkdir(parents=True,exist_ok=True)
    for mode in LAYOUTS:
        result=subprocess.run([str(exe),"--permuted"],input=payload(src,mode),
                              text=True,capture_output=True,check=True)
        s=summary(result.stdout,PLANS)
        audit(s,src)
        data[mode]=s
        with (dest/(mode+".csv")).open("x") as f:
            f.write(result.stdout)
        for tag,detail in s.items():
            table=detail["256"]
            baseline=data["original"][tag]["256"]["direct"]["cpu_ns"]
            print(mode,tag,"original direct over each plan",
                  *(round(baseline/x["cpu_ns"],3) for x in table.values()),flush=True)
    with (dest/"summary.json").open("x") as f:
        json.dump(data,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--src",type=Path,default=Path("results/mesh"))
    parser.add_argument("--out",type=Path,default=Path("build/timing-layout"))
    args=parser.parse_args()
    run(args.src,args.out)
