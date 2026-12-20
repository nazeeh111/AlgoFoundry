"""Recompute all recorded rates and the table in the manuscript extension."""
import csv
from pathlib import Path
import json
import math

ROOT=Path("results")


def check(ok,description):
    if not ok:
        raise ValueError(description)


def verify():
    panels=json.loads((ROOT/"mesh/summary.json").read_bytes())["panels"]
    baseline=ROOT/"mesh-timing"
    extension=ROOT/"mesh-layout"
    original=json.loads((baseline/"summary.json").read_bytes())
    layouts=json.loads((extension/"summary.json").read_bytes())
    test_cases=[(baseline/"rounds.csv",original,["compiled","first","neighbor","leaf"])]
    check(set(layouts)=={"original","blocked","packed"},"layout coverage")
    for mode,rows in layouts.items():
        test_cases.append((extension/(mode+".csv"),rows,["compiled","minimum","backwards","shuffled"]))
    for file,summary,fused in test_cases:
        by_key={}
        with file.open() as f:
            for r in csv.DictReader(f):
                key=(r["panel"],r["plan"],r["width"],int(r["round"]))
                check(key not in by_key,"duplicate observation")
                by_key[key]=r
        def compare(tag,w,a,b):
            def per_round(name):
                rows=[by_key[tag,name,w,j] for j in range(11)]
                return [int(r["cpu_ns"])/int(r["repeats"])/1e6 for r in rows]
            x,y=per_round(a),per_round(b)
            return sorted(x)[5],sorted(y)[5],sum(u>v for u,v in zip(x,y))
        if file.name=="packed.csv":
            x,y,n=compare("50m-short","256","direct","direct-order")
            check((round(x,3),round(y,3),n)==(2.083,1.693,10),"identical-order comparison")
            x,y,n=compare("50m-long","64","direct","direct-order")
            check(round(x/y,3)==1.636,"identical-order ratio")
        if file.name=="original.csv":
            for tag,n in (("50m-short",11),("50m-long",10)):
                check(compare(tag,"256","shuffled","compiled")[2]==n,"paired shuffle count")
        count=len(by_key)
        check(count==1056,"timing coverage")
        check(summary.keys()==panels.keys(),"missing panel")
        for tag,stats in panels.items():
            n=stats["cells"]
            check(set(summary[tag])=={"1","16","64","256"},"wrong widths")
            for w,plans in summary[tag].items():
                check(set(plans)==set(fused)|{"direct","direct-order"},"missing plan")
                for name,detail in plans.items():
                    rows=[by_key.pop((tag,name,w,j)) for j in range(11)]
                    k=stats["direct"]-stats["optimum"] if name in fused else 0
                    check(detail["pairs"]==k and detail["cells"]==n,"matching count")
                    check(detail["references"]==int(w)*(n+stats["direct"]-2*k),"logical reads")
                    check(detail["bytes"]==32*k+20*(n-2*k),"storage accounting")
                    for r in rows:
                        check([int(r[t]) for t in ("cells","pairs","plan_bytes")]==
                              [n,k,detail["bytes"]],"bad plan metadata")
                        check(int(r["repeats"])==max(3,min(4096,math.ceil(240000/(n*int(w))))),
                              "iteration count")
                    for field in ("cpu_ns","elapsed_ns"):
                        values=sorted(int(r[field])/int(r["repeats"]) for r in rows)
                        check(values[0]>0 and values[5]==detail[field],"median")
                        check(plans["direct"][field]/values[5]==detail[field+"_ratio"],"ratio")
        check(not by_key,"unexpected trials")
        print(file,count,"interleaved timings verified")
    story=Path("docs/mesh.md").read_text()
    for tag,s in original.items():
        results=[s[str(w)]["compiled"]["cpu_ns_ratio"] for w in (1,16,64,256)]
        results.append(s["256"]["direct-order"]["cpu_ns_ratio"])
        expected=tag.replace("-"," ")+" | "+" | ".join(f"{x:.3f}" for x in results)+" |"
        check(expected in story,"printed timing table")
    for tag,s in layouts["original"].items():
        first=s["256"]["direct"]["cpu_ns"]
        out=[]
        for mode in ("original","packed","blocked"):
            t=layouts[mode][tag]["256"]
            out.extend(first/t[name]["cpu_ns"] for name in ("direct","compiled"))
        expected="| "+tag.replace("-"," ")+" | "+" | ".join(f"{x:.3f}" for x in out)+" |"
        print(expected)
        check(expected in story,"printed layout table")


if __name__=="__main__":
    verify()
