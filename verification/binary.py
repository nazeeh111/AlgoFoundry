"""Replay compiled forecasts, including every previously recorded error."""
from pathlib import Path
from hashlib import sha256
from itertools import permutations
from math import factorial
import gzip
import json
import os
import subprocess
import argparse


def confirm(flag,reason):
    if not flag:
        raise ValueError(reason)


def order_witness():
    rows=[]
    # Give the keys alternating fixed colors. All relative orders of these
    # labels are feasible, since an arbitrarily long path is permitted.
    for k in range(2,10):
        accepted=0
        for row in permutations(range(1,k+1)):
            seq=(0,)+row+(k+1,)
            if not all((a^b)&1 for a,b in zip(seq,seq[1:])):
                continue
            accepted+=1
            for j in range(1,k):
                check=list(seq)
                check[j],check[j+1]=check[j+1],check[j]
                confirm(sum((a^b)&1 for a,b in zip(check,check[1:]))==k-1,"adjacent swap")
        confirm(accepted==factorial((k+1)//2)*factorial(k//2),"alternating path count")
        rows.append(accepted)
    return rows


def audit(exe):
    r=Path("results/edit-test")
    reference=json.loads((r/"accuracy.json").read_bytes())
    raw=gzip.decompress((r/"predictions.json.gz").read_bytes())
    confirm(sha256(raw).hexdigest()==reference["sha256"],"raw panel integrity")
    records=json.loads(raw)
    content=[]
    for d in records:
        content.append([d["tag"],len(d["parent"]),len(d["rows"]),*d["parent"]])
        for row in d["rows"]:
            content.append([len(row["cuts"]),*row["cuts"],row["answer"],*row["predictions"]])
    text="".join(" ".join(map(str,row))+"\n" for row in content)
    result=subprocess.run([str(exe),"predictions"],text=True,input=text,capture_output=True)
    confirm(result.returncode==0,"compiler discrepancy "+result.stderr[-500:])
    counts,errors=result.stdout.splitlines()
    expected=[v["total"]-v["exact"] for v in reference["methods"]["all"]]
    confirm(list(map(int,errors.split()))==expected,"errors changed")
    graphs,questions,indices,answers,bad=map(int,counts.split())
    confirm((graphs,questions,indices,answers,bad)==(432,2970,432*96,2970*96,sum(expected)),
            "coverage mismatch")
    return dict(orientations=graphs,queries=questions,indices=indices,answers_per_interface=answers,
                incorrect_preserved=bad,per_program_errors=expected,comparison_counts=order_witness())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path)
    opts=p.parse_args()
    binary=Path("build/test-binary")
    binary.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-Wall","-Wextra","-pedantic","-O2",
                    "tests/binary.cpp","-o",str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
    obj=audit(binary)
    print(obj["answers_per_interface"],"forecasts per type of input ordering with",
          obj["incorrect_preserved"],"erroneous predictions preserved")
    if opts.out:
        opts.out.parent.mkdir(parents=True,exist_ok=True)
        if not opts.out.exists():
            with opts.out.open("x") as f:
                json.dump(obj,f,indent=2,sort_keys=True)
                f.write("\n")
        confirm(json.loads(opts.out.read_bytes())==obj,"unexpected existing compilation result")
