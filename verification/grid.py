"""Check the fixed benchmark and its timings against regenerated workloads.

The independent value check clips the additions first and sweeps rows.
It uses no project query implementation. The workload generator alone
is shared, with explicit source digests from the original run.
"""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from random import Random
import runpy
from statistics import median
import subprocess

FREEZE = "201f0962bb64309f38ad6ae2b7f281398ddd23af"


def check(ok, key):
    if not ok:
        raise ValueError(key)


def clipped(rectangles, query):
    """Column segments, maintained by a binary tree through the row sweep."""
    x,z,y,u = query
    events = {y: [], u+1: []}
    points = {x,z+1}
    for a,b,c,d,w in rectangles:
        a,b,c,d = max(a,x),min(b,z),max(c,y),min(d,u)
        if a>b or c>d or not w:
            continue
        events.setdefault(c,[]).append((a,b+1,w))
        events.setdefault(d+1,[]).append((a,b+1,-w))
        points.update((a,b+1))
    points = sorted(points)
    columns = {v:j for j,v in enumerate(points)}
    n = len(points)-1
    size = 1 << (n-1).bit_length()
    key = [(float("inf"),0,0)]*(2*size)
    add = [0]*(2*size)
    for j in range(n):
        key[size+j] = (0,points[j+1]-points[j],points[j])

    def merge(v):
        a,b = key[2*v],key[2*v+1]
        if a[0]==b[0]:
            key[v] = a[0]+add[v],a[1]+b[1],a[2]
        else:
            win = a if a[0]<b[0] else b
            key[v] = win[0]+add[v],win[1],win[2]

    for j in range(size-1,0,-1):
        merge(j)

    def insert(j,v):
        add[j] += v
        a,b,c = key[j]
        key[j] = a+v,b,c

    def update(l,r,v):
        i,j = l+size,r+size
        while i<j:
            if i&1:
                insert(i,v)
                i += 1
            if j&1:
                j -= 1
                insert(j,v)
            i //= 2
            j //= 2
        i,j = (l+size)//2,(r-1+size)//2
        while i:
            merge(i)
            if i!=j:
                merge(j)
            i //= 2
            j //= 2

    rows = sorted(events)
    best = None
    for c,d in zip(rows,rows[1:]):
        for a,b,v in events[c]:
            update(columns[a],columns[b],v)
        v,k,a = key[1]
        if best is None or v<best[0]:
            best = v,k*(d-c),a,c
        elif v==best[0]:
            best = v,best[1]+k*(d-c),*min((a,c),best[2:])
    return best


def read(path):
    return json.loads(path.read_bytes())


def check_one(driver, i, m, root, binary=None):
    kind = driver["KINDS"][i]
    key = f"{kind}-{m}"
    data = driver["case"](i,m,int(FREEZE[:12],16))
    stream = driver["serialize"](data)
    row = read(root/(key+".json"))
    check((row["kind"],row["updates"],row["queries"])==(kind,m,16*m),key)
    check(row["inputs"]==sha256(stream).hexdigest(),key+" inputs")
    q = row["measurements"]
    check(set(q)==set(driver["NAMES"]),key+" methods")
    stats = {}
    for k in driver["NAMES"]:
        values = q[k]
        check(len(values)==3,key+" repeats")
        check(len({v["bytes"] for v in values})==1,key+" varying payload")
        for v in values:
            check(0<v["bytes"] and v["peak_rss"]>=v["prebuild_rss"]>=0,key+" sizes")
            for unit in ("cpu","wall"):
                check(all(isfinite(v[t][unit]) and v[t][unit]>=0 for t in ("build","first","all")),
                      key+" invalid timing")
                check(v["first"][unit]<=v["all"][unit],key+" clock")
        s = {t:median(v[t]["cpu"] for v in values) for t in ("build","first","all")}
        for t in ("first","all"):
            s[t+"_total"] = median(v["build"]["cpu"]+v[t]["cpu"] for v in values)
        s["peak_rss"] = median(v["peak_rss"] for v in values)
        s["bytes"] = values[0]["bytes"]
        stats[k] = s
    if binary:
        out = subprocess.check_output([binary,"--stdin"],input=stream)
        check(sha256(out).hexdigest()==row["answers"],key+" replay")
        answers = out.splitlines()
        check(len(answers)==len(data[-1]),key+" rows")
        selected = list(range(8))+Random(i+32*m).sample(range(8,len(answers)),4)
        for j in selected:
            v = clipped(data[-2],data[-1][j])
            check(tuple(map(int,answers[j].split()))==v, key+f" query {j}")
    return stats


def inspect(root, binary=None, quiet=False):
    driver = runpy.run_path("bench/grid_time.py")
    meta = read(root/"meta.json")
    check(meta["seed"]==int(FREEZE[:12],16) and meta["smoke"] is False, "freeze")
    check(meta["files"]==driver["files"](),"input files changed")
    result = {}
    for i,kind in enumerate(driver["KINDS"]):
        for m in driver["SIZES"]:
            row = check_one(driver,i,m,root,binary)
            if not quiet:
                print(kind,m,*(f"{k}={v['all_total']*1000:.2f}ms" for k,v in row.items()),flush=True)
            result[kind,m] = row
    return result


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/grid-time"))
    p.add_argument("--binary",type=Path)
    args = p.parse_args()
    inspect(args.root,args.binary)
    print("Native answers and independent spot checks passed" if args.binary else
          "Workloads, source identities and timing structure checked. Pass --binary for answer replay.")
