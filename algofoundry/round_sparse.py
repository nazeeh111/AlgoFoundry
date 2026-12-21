"""What can a short program learn from the exact same terminal feedback?"""
import argparse
import subprocess
import resource
from math import gcd
from time import process_time,perf_counter
from pathlib import Path
from hashlib import sha256

from .round_source import experiment,cached,SOURCE
from .rounding import FEATURES
from .scan_search import read,save
from .scan import check


def grammar():
    d=len(FEATURES)
    yield from ((i,i,a,0) for i in range(d) for a in (-1,1))
    for i in range(d):
        for j in range(i+1,d):
            for a in range(-3,4):
                for b in range(-3,4):
                    if a and b and gcd(a,b)==1:
                        yield i,j,a,b


def weights(code):
    i,j,a,b=code
    out=[0]*len(FEATURES)
    out[i]+=a
    out[j]+=b
    return out


class Sparse:
    def __init__(self,w):
        check(len(w)==len(FEATURES) and all(type(v) is int for v in w),"integer weights")
        self.coeff=tuple((i,v) for i,v in enumerate(w) if v)

    def __call__(self,x):
        return max(range(len(x)),key=lambda j:sum(v*round(1.e7*x[j][i]) for i,v in self.coeff))


def cpu():
    workers=resource.getrusage(resource.RUSAGE_CHILDREN)
    return process_time()+workers.ru_utime+workers.ru_stime


def convert(item):
    g=item
    lines=[f"{g.root} {g.size} {len(g.terminals)}"]
    low,high=g.gain*g.real,g.gain*g.limit
    for v in g.terminals:
        z=round(10**6*min(32,(v-low)/(high-low)))
        lines.append(f"{int(v>high)} {z}")
    for j,(code,rows,kids) in enumerate(sorted(t for layer in g.levels.values() for t in layer)):
        check(code==j,"node id")
        lines.append(str(len(kids)))
        for row,child in zip(rows,kids,strict=True):
            lines.append(str(child)+" "+" ".join(str(round(v*1.e7)) for v in row))
    return "\n".join(lines)


def run(src,cache,number,exe,out,cost,model):
    start,wall=cpu(),perf_counter()
    codes=list(grammar())
    check(len(codes)==12240,"wrong grammar")
    lines=[f"{len(FEATURES)} 3"]
    manifest={}
    for stage in range(3):
        lines.append(str(3*number))
        for j in range(number):
            name,spec=experiment(stage,j)
            path=src/(name+".json")
            row=read(path)
            graphs=cached(row,cache/(name+".z"))
            check(len(graphs)==3 and all(g.spec==spec for g in graphs),"wrong grid")
            lines.extend(convert(g) for g in graphs)
            manifest[name]=sha256(path.read_bytes()).hexdigest()
    raw=("\n".join(lines)+"\n").encode("ascii")
    packed=cpu()
    process=subprocess.run([str(exe.resolve())],input=raw,stdout=subprocess.PIPE,check=True)
    events=iter(process.stdout.decode("ascii").splitlines())
    report=[]
    for step in range(3):
        decisions,comparisons=map(int,next(events).split())
        score=[list(map(int,next(events).split())) for _ in codes]
        def rank(j):
            i,k,a,b=codes[j]
            return tuple(score[j])+(int(i!=k),abs(a)+abs(b),j)
        best=min(range(len(codes)),key=rank)
        rule=weights(codes[best])
        count=(step+1)*3*number
        print(step,count-score[best][0],"/",count,[(k,v) for k,v in zip(FEATURES,rule) if v],flush=True)
        report.append(dict(trials=count,decisions=decisions,comparisons=comparisons,
                           scores=score,rule=rule,selected=best))
    check(next(events,None) is None,"excess records")
    data=dict(seed=SOURCE,files=manifest,number=number,grammar=len(codes),sequence=report,
              digest=sha256(raw).hexdigest())
    save(out,data)
    if model:
        save(model,dict(features=FEATURES,weights=report[-1]["rule"],source=SOURCE))
    if cost:
        save(cost,dict(cpu=cpu()-start,elapsed=perf_counter()-wall,prepare=packed-start))


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--src",type=Path,required=True)
    arg.add_argument("--cache",type=Path,required=True)
    arg.add_argument("--number",type=int,required=True)
    arg.add_argument("--exe",type=Path,default=Path("build/round_sparse"))
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--cost",type=Path)
    arg.add_argument("--model",type=Path)
    run(**vars(arg.parse_args()))
