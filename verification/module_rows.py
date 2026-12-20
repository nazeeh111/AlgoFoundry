"""Check all possible module widths through first distinguishing order seven."""
from math import gcd
from pathlib import Path
import argparse
import json
import os
import subprocess


def count(r,h):
    # Count bounded vectors by the two endpoint budgets, independently
    # of the recursive generator. Unlimited multiplicities are allowed.
    table=[[0]*(h+1) for _ in range(h+1)]
    table[0][0]=1
    for i in reversed(range(1,r)):
        left,right=i//gcd(i,r),(r-i)//gcd(i,r)
        for a in range(left,h+1):
            for b in range(right,h+1):
                table[a][b]+=table[a-left][b-right]
    return sum(map(sum,table))


def verify():
    exe=Path("build/module-rows")
    exe.parent.mkdir(exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O3","-pedantic","-Wall","-Wextra",
                    "tests/module_rows.cpp","-o",str(exe)],check=True)
    trace=subprocess.run([str(exe)],check=True,text=True,capture_output=True)
    rows=iter(trace.stdout.splitlines())
    answer=[]
    for k in range(2,8):
        limit=2*k+(1<<k)
        group=[]
        for r in range(k,limit//2-k+1):
            h=(limit-2*r)//4
            a,b,c,n,classes,score=map(int,next(rows).split())
            if (a,b,c,n)!=(k,r,h,count(r,h)) or classes>n:
                raise ValueError("population count")
            group.append(dict(width=r,rows=n,keys=classes,best=None if score<0 else score))
        best=min(x["best"] for x in group if x["best"])
        if best!=limit:
            raise ValueError("unexpected better population "+str((k,best)))
        answer.append(dict(k=k,cost=best,widths=group))
        print(k,best,len(group),sum(x["rows"] for x in group),"populations",flush=True)
    if next(rows,None) is not None:
        raise ValueError("extra tests")
    return answer


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    opt=p.parse_args()
    data=verify()
    file=Path("results/scan-populations.json")
    if opt.create:
        with file.open("x") as target:
            target.write(json.dumps(data,separators=(",",":"),sort_keys=True)+"\n")
    if json.loads(file.read_bytes())!=data:
        raise ValueError("population results changed")
