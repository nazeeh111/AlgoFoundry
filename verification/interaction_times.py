"""Audit the row-product experiment from signed branch factors and raw clocks.

Use only the frozen input generator. The native algorithms and model
interpreter are not imported.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
import argparse
import csv
import json
import runpy

SEED="2043a350149558d53da3143016e31686f03a752b"


def check(flag,msg):
    if not flag:
        raise ValueError(msg)


def combine(x,y):
    return x[0]*y[0],x[1]*y[0]+x[0]*y[1]


def factor(x,weight):
    return 1-x[0],-x[1]-weight*x[0]


def expected(p,w):
    # Recompute the signed sum of connected supersets. The two entries
    # are the constant and first-order terms of each optional branch.
    n=len(p)
    edges=[[] for _ in range(n)]
    unit=(1,0)
    down=[unit]*n
    rest=[unit]*n
    for j,u in enumerate(p):
        if u>=0:
            edges[u].append(j)
    for v in reversed(range(n)):
        for j in edges[v]:
            down[v]=combine(down[v],factor(down[j],w[j]))
    first=[0]*n
    second=[0]*n
    for i,children in enumerate(edges):
        if not children:
            continue
        suffix=[unit]
        for j in reversed(children[1:]):
            suffix.append(combine(suffix[-1],factor(down[j],w[j])))
        prefix=rest[i]
        for j in children:
            other=combine(prefix,suffix.pop())
            first[j],second[j]=combine(down[j],other)
            rest[j]=factor(other,w[j])
            prefix=combine(prefix,factor(down[j],w[j]))
    return first,second


def digest(*rows):
    d=sha256()
    for row in rows:
        d.update((" ".join(map(str,row))+"\n").encode())
    return d.hexdigest()


def verify(root):
    obj=json.loads((root/"times.json").read_bytes())
    check(obj["seed"]==SEED,"wrong timing seed")
    groups=defaultdict(dict)
    with (root/"timings.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            tag=row["tag"]
            n=int(row["n"])
            method=row["method"]
            block=groups[tag,method]
            j=int(row["round"])
            r=int(row["repeats"])
            check(n==int(tag.split("-")[-1]) and j not in block and 0<r<=2048,"round")
            t,u=int(row["cpu_ns"]),int(row["wall_ns"])
            capacity={"projection":32,"counts":24,"columns":12}[method]
            check(int(row["scratch"])==capacity*n and int(row["output"])==16*n and t>0 and u>0,
                  "payload or timing")
            block[j]=(t/r,u/r,n*capacity,n*16)
    count=total=0
    ratios=defaultdict(list)
    wins=Counter()
    matrices=runpy.run_path("algofoundry/interaction_inputs.py")
    for name,p,w,seed in matrices["timing"](SEED):
        case=obj["measurements"][name]
        n=len(p)
        check(case["input_sha256"]==digest([name,n,seed],p,w),"input differs")
        check(case["output_sha256"]==digest(*expected(p,w)),"weighted answers "+name)
        methods=["projection","counts"]+(["columns"] if n<=1024 else [])
        check(set(methods)==set(case["medians"]),"methods")
        for k in methods:
            times=groups.pop((name,k))
            check(sorted(times)==list(range(11)),"number of interleaved blocks")
            summary=list(map(median,zip(*times.values())))
            check(summary==case["medians"][k],"timing summary")
        t=case["medians"]
        for j in (0,1):
            x=t["projection"][j]
            y=t["counts"][j]
            ratios[j].append(y/x)
            wins[j,"projection" if x<y else "counts" if y<x else "tie"]+=1
        if "columns" in methods:
            ratios[2].append(t["columns"][0]/t["projection"][0])
        count+=1
        total+=n
        if count%9==0:
            print(n,"verified",flush=True)
    check(count==45 and total==obj["vertices"] and not groups and len(obj["measurements"])==45,
          "incomplete panel")
    print("Verified",total,"vertices on 45 inputs")
    print("Wins",dict(wins))
    print("Median ratios for counts CPU, counts elapsed and columns CPU",
          [median(ratios[i]) for i in range(3)])


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("folder",type=Path,nargs="?",default=Path("results/interaction-timing"))
    verify(a.parse_args().folder)
