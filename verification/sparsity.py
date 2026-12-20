"""Retrospective falsification of the single-rule gate and the sample count."""
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from math import comb,gcd,prod
from pathlib import Path
from time import perf_counter
import argparse
import gzip
import json
import os
import subprocess


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def read(name):
    f=Path(name)
    return json.loads(gzip.decompress(f.read_bytes()) if f.suffix==".gz" else f.read_bytes())


def primitive(v):
    den=gcd(*v)
    check(den,"zero direction")
    if next(x for x in v if x)<0:
        den=-den
    return [x//den for x in v]


def features(x,k):
    return [prod(t) for t in combinations_with_replacement(x,k)]


def evaluate(v,x):
    def value(a,b):
        return sum(i*j for i,j in zip(a,b,strict=True))
    num=value(v[:56],features(x,3))
    den=value(v[56:],features(x,2))
    return Q(num,den) if den else None


def variant():
    root=Path("results/laws")
    u,w=read(root/"connected.json.gz")["75"]["space"]
    true=read(root/"selected.json")["weights"]
    profiles=[x["coefficients"] for x in read(root/"profiles.json")["items"]]
    def valid(v):
        return all(evaluate(v,row[:-1])==row[-1] for row in profiles[:75])
    # In a two-dimensional space a maximally sparse vector kills a
    # nonzero coordinate unless all directions have the same support.
    lines={tuple(primitive([b*x-a*y for x,y in zip(u,w)]))
           for a,b in zip(u,w) if a or b}
    candidates=sorted((sum(bool(x) for x in v),list(v)) for v in lines)
    check(candidates[0][1]==true and candidates[0][0]<candidates[1][0],"sparse tie")
    first=u if primitive(u)!=true else w
    for k in range(76):
        trial=primitive([x+k*y for x,y in zip(first,true)])
        if valid(trial):
            break
    else:
        raise ValueError("at most one forbidden multiple per record")
    check(valid(true) and trial!=true,"two exact candidates")
    rows=[]
    for f in sorted(Path("results/law-output").glob("*-*.json.gz")):
        case=read(f)
        x=case["results"]["final"]["predictions"][0]["inputs"]
        a,b=evaluate(trial,x),evaluate(true,x)
        label="pole" if a is None else "different" if a!=b else "same"
        rows.append(dict(tag=case["tag"],alternative=str(a),chosen=str(b),status=label))
    check(len(rows)==114,"coverage")
    counts=Counter(z["status"] for z in rows)
    print(len(candidates),"distinct coordinate-zero lines",counts,flush=True)
    return dict(alternative=trial,multiple=k,changed_next=evaluate(trial,profiles[75][:-1])!=profiles[75][-1],
                supports=sorted(n for n,v in candidates),counts=counts,cases=rows)


def discrete(exe,prefixes=False):
    known=read("model/law.json")["weights"]
    profiles=[x["coefficients"] for x in read("results/laws/profiles.json")["items"]]
    res=[]
    for m in ([7,6,5,4] if prefixes else [8,16,32]):
        den=[features(row[:-1],2) for row in profiles[:m]]
        matrix=[features(row[:-1],3)+[-row[-1]*x for x in r] for row,r in zip(profiles[:m],den)]
        check(all(sum(x*y for x,y in zip(known,v))==0 for v in matrix),"true relation")
        # The first eight entries are search keys. Repeated constraints
        # pad the exploratory shorter prefixes without adding evidence.
        pad=max(0,8-m)
        den.extend([den[-1]]*pad)
        matrix.extend([matrix[-1]]*pad)
        payload=str(m+pad)+"\n"+"".join(" ".join(map(str,row))+"\n" for row in matrix+den)
        result=subprocess.run([str(exe)],text=True,input=payload,capture_output=True,check=True)
        head,*samples=result.stdout.splitlines()
        halves,lookups,matched,hits,survive=map(int,head.split())
        vectors=[]
        for line in samples:
            v=[0]*77
            for j in map(int,line.split()):
                if j:
                    check(v[abs(j)-1]==0,"repeated term")
                    v[abs(j)-1]=1 if j>0 else -1
            check(primitive(v)==v and all(evaluate(v,q[:-1])==q[-1] for q in profiles[:m]),"candidate")
            vectors.append(v)
        check(halves==sum(comb(77,i)*2**i for i in (1,2,3)) and lookups==4*comb(77,3),"search volume")
        check(survive>=1 and (survive>16 or known in vectors),"missing known solution")
        print(m,head,flush=True)
        res.append(dict(measurements=m,index=halves,lookups=lookups,matches=matched,
                        zero_residual=hits,survivors=survive,examples=vectors,
                        represented=sum(comb(77,i)*2**(i-1) for i in range(1,7))))
        if survive==1 and not prefixes:
            break
    return res


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("results/sparsity.json"))
    p.add_argument("--create",action="store_true")
    p.add_argument("--cost",type=Path)
    p.add_argument("--short",action="store_true",help="exploratory shorter prefixes only")
    opt=p.parse_args()
    v=variant() if not opt.short else None
    exe=Path("build/sparse-test")
    exe.parent.mkdir(exist_ok=True)
    subprocess.run([os.environ.get("CXX","c++"),"-O3","-std=c++17","-Wall","-Wextra","-pedantic",
                    "tests/sparsity.cpp","-o",str(exe)],check=True)
    import resource
    start=perf_counter()
    cpu=resource.getrusage(resource.RUSAGE_CHILDREN)
    data=discrete(exe,True) if opt.short else dict(variant=v,discrete=discrete(exe))
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    if opt.cost:
        with opt.cost.open("x") as f:
            f.write(json.dumps(dict(cpu=end.ru_utime+end.ru_stime-cpu.ru_utime-cpu.ru_stime,
                                    elapsed=perf_counter()-start))+"\n")
    if opt.create:
        with opt.out.open("x") as f:
            f.write(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n")
    check(data==read(opt.out),"different sparse-search answer")
