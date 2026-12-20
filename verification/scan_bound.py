"""Check each basis change and re-enumerate the entire certified graph search.

The verifier uses the binomial expansion of a complex power for the tests
and computes determinants directly. No learner or matrix optimizer is used.
"""
from hashlib import sha256
from itertools import permutations
from math import comb,gcd,prod
from pathlib import Path
import argparse
import json
import runpy

support=runpy.run_path(str(Path(__file__).with_name("scan_search.py")))
check=support["check"]
normalize=support["normalize"]


def determinant(rows):
    n=len(rows)
    total=0
    for perm in permutations(range(n)):
        term=prod(row[j] for j,row in zip(perm,rows))
        if term:
            parity=sum(a>b for j,b in enumerate(perm) for a in perm[:j])%2
            total+=(-1 if parity else 1)*term
    return total


def test(i,r,j):
    z=2*i-r
    y=r*r-z*z
    return (-1)**i*sum(comb(j,2*t)*z**(j-2*t)*(-y)**t for t in range(j//2+1))


def basis(record):
    r,k=record["r"],record["k"]
    n=r-k+1
    data=record["columns"]
    check(len(data)==n and all(len(col)==2*n+r+1 and all(type(v) is int for v in col)
                                for col in data),"payload shape")
    for index,col in enumerate(data):
        x=col[n:-n]
        check(all((i*v)%r==0 for i,v in enumerate(x)),"violates wiring")
        moment=[(-1)**j*sum(comb(i,j)*v for i,v in enumerate(x)) for j in range(r+1)]
        check(not any(moment[:k]),"insufficient vanishing")
        check(moment[k:]==[c*(r//gcd(j,r)) for j,c in enumerate(col[-n:],k)],"bad coordinates")
        observed=[sum(v*test(i,r,j) for i,v in enumerate(x)) for j in range(n)]
        check(observed==col[:n] and not any(observed[:index]) and observed[index]>0,
              "invalid triangular test")
    check(abs(determinant([col[-n:] for col in data]))==1,"unproven coverage")
    return data


def replay(proof):
    k,r,cap=(proof[a] for a in ("k","r","ceiling"))
    limit=cap-2*r
    if limit<2*k:
        check(proof["best"] is None and proof["skipped"]=="population lower bound","invalid skip")
        return
    cols=basis(proof)
    n=len(cols)
    counts=[0]*n
    leaves=0
    candidates=[]
    def extend(prefix):
        nonlocal leaves
        h=len(prefix)
        if h==n:
            leaves+=1
            x=[sum(a*col[j] for a,col in zip(prefix,cols)) for j in range(n,n+r+1)]
            mass=sum(map(abs,x))
            if mass>limit or not sum(v*i**k for i,v in enumerate(x)):
                return
            weighted=sum(i*t for i,t in enumerate(x) if t>0)
            check(weighted%r==0 and mass%2==0,"fractional graph")
            required=max(weighted//r,mass//2-weighted//r)
            if 2*r+4*required<=cap:
                candidates.append(normalize(x,k))
            return
        counts[h]+=1
        prev=sum(v*c[h] for v,c in zip(prefix,cols))
        step=cols[h][h]
        low=-(limit*r**h)-prev
        high=limit*r**h-prev
        first,frac=divmod(low,step)
        for value in range(first+bool(frac),1+high//step):
            if value>=0 or any(prefix):
                extend(prefix+[value])
    extend([])
    check(proof["visits"]==counts and proof["leaves"]==leaves and proof["accepted"]==len(candidates),
          "search did not cover interval")
    check(proof["best"]==min(candidates,key=support["score"],default=None),"different minimum")


def verify(file,source):
    data=json.loads(file.read_bytes())
    check(sha256(source.read_bytes()).hexdigest()==data["sha256"],"source changed")
    study=json.loads(source.read_bytes())
    check(set(data["entries"])==set(study)==set(map(str,range(2,15))),"orders")
    leaves=0
    for k in range(2,15):
        row=data["entries"][str(k)]
        cap=min(z["cost"] for z in study[str(k)].values() if z)
        check(len(row["proof"])==7 and row["limit"]==cap,"width panel")
        for r,witness in enumerate(row["proof"],k):
            check((witness["k"],witness["r"],witness["ceiling"])==(k,r,cap),"case mismatch")
            replay(witness)
            leaves+=witness.get("leaves",0)
        best=min((w["best"] for w in row["proof"] if w["best"]),key=support["score"])
        check(best==row["best"],"wrong best over widths")
        print(k,best["cost"],best["r"],flush=True)
    print(leaves,"terminal integer choices checked across 91 widths")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--file",type=Path,default=Path("results/scan-bound.json"))
    p.add_argument("--source",type=Path,default=Path("results/scan-search/summary.json"))
    a=p.parse_args()
    verify(a.file,a.source)
