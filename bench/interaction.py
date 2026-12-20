"""Time complete weighted pair row queries and preserve all raw trials."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter
import argparse
import os
import subprocess
from algofoundry.interaction import Algebra,require
from algofoundry.interaction_compile import header
from algofoundry.interaction_inputs import timing
from algofoundry.learn_interactions import write


def line(values):
    return " ".join(map(str,values))+"\n"


def build():
    exe=Path("build/interaction-bench")
    exe.parent.mkdir(exist_ok=True,parents=True)
    expected=header(Algebra.load("model/interaction.json"))
    require(expected==Path("kernels/interaction_weights.hpp").read_text(),"regenerate model header")
    subprocess.run([os.environ.get("CXX","c++"),"-O3","-std=c++17","-Wall","-Wextra","-pedantic",
                    "bench/interaction.cpp","-o",str(exe)],check=True)
    return exe


def main(seed,out):
    exe=build()
    out.mkdir(parents=True,exist_ok=False)
    meta={}
    total=0
    start=perf_counter()
    with (out/"timings.csv").open("x") as f:
        f.write("tag,n,method,round,repeats,cpu_ns,wall_ns,scratch,output\n")
        for tag,p,w,order in timing(seed):
            n=len(p)
            text=line([tag,n,order])+line(p)+line(w)
            result=subprocess.run([str(exe)],input=text,text=True,capture_output=True,check=True)
            title,first,mixed,*table=result.stdout.splitlines()
            methods=3 if n<=1024 else 2
            require(title.split()==[tag,str(n),str(methods)] and len(table)==11*methods,"incomplete timing")
            require(len(first.split())==n and len(mixed.split())==n,"incomplete row answer")
            summary=defaultdict(list)
            for row in table:
                name,size,k,j,r,c,b,s,o=row.split(",")
                require(name==tag and int(size)==n and int(j)==len(summary[k]),"wrong timing group")
                summary[k].append((int(c)/int(r),int(b)/int(r),int(s),int(o)))
                f.write(row+"\n")
            f.flush()
            medians={k:list(map(median,zip(*q))) for k,q in summary.items()}
            total+=n
            meta[tag]=dict(medians=medians,input_sha256=sha256(text.encode()).hexdigest(),
                           output_sha256=sha256((first+"\n"+mixed+"\n").encode()).hexdigest())
            print(tag,{k:round(v[0]/1000,2) for k,v in medians.items()},flush=True)
    write(out/"times.json",dict(seed=seed,vertices=total,measurements=meta,elapsed=perf_counter()-start))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",required=True)
    parser.add_argument("--out",type=Path,default=Path("build/interaction-timing"))
    opts=parser.parse_args()
    main(opts.seed,opts.out)
