"""Independent batches for the prospective post-timing dispatch comparison."""
from collections import Counter
from io import StringIO
from pathlib import Path
from time import perf_counter
from statistics import median
import argparse
import csv

from algofoundry.compress import write
from algofoundry.edit_inputs import generator,tree,orient,FAMILIES
from .edits import build,invoke,line

SEED="0d51c85f8d5ed340ffdb748df4a2de3d09dad634"
ROUTES=("empty","single","scan","early","restart")


def challenges():
    for name in FAMILIES+("series","mixed"):
        rng=generator(SEED,"dispatch/"+name)
        if name in FAMILIES:
            n=65536
            edges=tree(name,n,rng)
        else:
            n=65535
            m=n//3
            edges=[(i-1,i) for i in range(1,m)]
            for i in range(m):
                edges.append((i,i+m))
                edges.append((i+m if name=="series" or rng.randrange(2) else i,i+2*m))
        parent,_=orient(edges,0)
        groups=[]
        for k in (1,2,8,32,n//4):
            groups.append((k,[rng.sample(range(1,n),k) for _ in range(64 if k<=32 else 8)]))
        yield name,parent,groups


def prepare():
    for name,p,groups in challenges():
        yield line([name,len(p),*p])
        yield line([len(groups)])
        for k,batch in groups:
            yield line([k,len(batch)])
            for cuts in batch:
                yield line(cuts)


def summary(raw):
    results={}
    marks=set()
    for x in csv.DictReader(StringIO(raw)):
        case=x["tag"]
        k=x["k"]
        r=results.setdefault(case,dict(build={},query={},routes={}))
        stage=x["stage"]
        if stage=="answers":
            continue
        if stage=="routes":
            pairs=[tuple(map(int,s.split("/"))) for s in x["payload"].split()]
            if len(pairs)!=int(x["cases"]) or max(v for _,v in pairs)>4*int(k):
                raise ValueError("route count")
            r["routes"][k]=dict(Counter(ROUTES[j] for j,v in pairs))
            continue
        mark=(case,stage,k,x["method"],int(x["round"]))
        if mark in marks:
            raise ValueError("repeated trial")
        marks.add(mark)
        sub=r["build"] if stage=="build" else r["query"].setdefault(k,{})
        times=sub.setdefault(x["method"],dict(cpu=[],wall=[],bytes=int(x["payload"])))
        for m,j in (("cpu","cpu_ns"),("wall","elapsed_ns")):
            times[m].append(int(x[j])/(int(x["cases"])*int(x["repeats"])))
    if len(marks)!=8*(9*6+11*26):
        raise ValueError("coverage")
    for name,r in results.items():
        for row in [r["build"],*r["query"].values()]:
            for stats in row.values():
                for m in ("cpu","wall"):
                    stats[m]=median(stats[m])
    return results


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/dispatch"))
    dest=p.parse_args().out
    if dest.exists():
        raise ValueError("use a new destination")
    build()
    start=perf_counter()
    text,checksum=invoke("dispatch",prepare())
    elapsed=perf_counter()-start
    dest.mkdir(parents=True)
    with (dest/"dispatch.csv").open("x") as csvfile:
        csvfile.write(text)
    measured=summary(text)
    write(dest/"times.json",dict(summary=measured,seed=SEED,digest=checksum,seconds=elapsed))
    for family,result in measured.items():
        print(family,result["routes"]["8"],{k:round(v["cpu"]) for k,v in result["query"]["8"].items()})
