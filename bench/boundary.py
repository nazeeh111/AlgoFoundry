"""Measure the compiled policy's graph stage separately from circuit I/O."""
from pathlib import Path
from time import process_time_ns,perf_counter_ns
from statistics import median
import json
import argparse
from algofoundry.boundary import schedule,MODEL


def family(k):
    g=[set() for _ in range(5+16*k)]
    def edge(u,v):
        g[u].add(v)
        g[v].add(u)
    nxt=5
    for j in range(1,5):
        for start in (0,j):
            last=start
            for _ in range(2*k):
                edge(last,nxt)
                last=nxt
                nxt+=1
            edge(last,j)
    return g


def bench(dest):
    model=json.loads(MODEL.read_bytes())
    dest.parent.mkdir(parents=True,exist_ok=True)
    data=[]
    for k in (1,4,16,64,256,1024,4096):
        adj=family(k)
        runs=[]
        for r in range(4):
            wall,cpu=perf_counter_ns(),process_time_ns()
            picked,counts=schedule(adj,model)
            elapsed=process_time_ns()-cpu
            clock=perf_counter_ns()-wall
            chosen=set(picked)
            if len(chosen)!=8*k+1 or any(adj[v]&chosen for v in chosen):
                raise ValueError("bad solution")
            if r:
                runs.append([elapsed,clock])
        item=dict(k=k,n=len(adj),initial_literal_vertex_visits=32*k*k,
                  picked=len(picked),runs_ns=runs,**counts)
        data.append(item)
        print(len(adj),len(picked),counts,median(x[0] for x in runs)/1e6,flush=True)
    with dest.open("x") as f:
        json.dump(data,f,indent=2)
        f.write("\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/scale.json"))
    bench(p.parse_args().out)
