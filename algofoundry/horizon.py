"""Construct an explicit linear-size teacher for a deployment radius bound."""
from collections import defaultdict
from pathlib import Path
import argparse
from .cactus_compiler import cycle_blocks
from .teaching_pair import pack,teachers
from .compress import reconstruct,write
from .matrix import validate
from .boundary import compile_program
from verification.pair import forced_values
from verification.structures import decode


def teaching_graph(radius,*,compact=False):
    """H_R when used in a pair, K_R for a three-test suite."""
    if radius<0:
        raise ValueError("radius must be nonnegative")
    graph=[]
    def vertex():
        i=len(graph)
        graph.append(set())
        return i
    def path(x,y,n):
        for j in range(n):
            z=vertex() if j<n-1 else y
            graph[x].add(z)
            graph[z].add(x)
            x=z
    # Least multiple of four >= R+3. The opposite vertex is forbidden
    # whenever the terminal junction is unavailable in every optimum.
    length=4*((radius+6)//4)
    def opposite(a,b):
        path(a,b,3)
        path(a,b,3)
    if compact:
        x,z=vertex(),vertex()
        path(x,z,1)
        path(x,z,3)
        arms=[(x,3),(z,4)]
        order=9+2*length
    else:
        x,z,y,h,p,q,u,w=[vertex() for _ in range(8)]
        path(x,z,2)
        path(x,y,1)
        path(y,z,1)
        path(y,h,1)
        for a,b in [(x,p),(z,q),(h,w)]:
            opposite(a,b)
        path(p,u,1)
        path(p,u,3)
        arms=[(u,3),(q,4),(h,3),(w,4)]
        order=33+4*length
    for root,n in arms:
        tip=vertex()
        path(root,tip,n)
        path(tip,tip,length)
    if len(graph)!=order:
        raise ValueError("size formula")
    return graph


def decorate(graph):
    """Root a simple cactus and encode child blocks for the matrix construction."""
    rings=cycle_blocks(graph)
    blocks=[[] for _ in graph]
    occupied=set()
    for cycle in rings:
        for i,u in enumerate(cycle):
            a=cycle[i+1:]+cycle[:i]
            occupied.add(tuple(sorted((u,a[0]))))
            blocks[u].append(tuple(a))
    for u,ns in enumerate(graph):
        for v in sorted(ns):
            if tuple(sorted((u,v))) not in occupied:
                blocks[u].append((v,))
    seen=set()
    def visit(v):
        seen.add(v)
        out=[]
        for path in blocks[v]:
            if any(x in seen for x in path):
                continue
            seen.update(path)
            out.append(tuple(visit(x) for x in path))
        return tuple(out)
    t=visit(0)
    if len(seen)!=len(graph) or len(decode(t)[0])!=len(graph):
        raise ValueError("unreached vertex")
    return t


def types(g):
    marked=set()
    for c in cycle_blocks(g):
        if sum(len(g[i])>2 for i in c)==1:
            marked.update(i for i in c if len(g[i])==2)
    return [(len(ns),sum(len(g[v]) for v in ns),int(i in marked)) for i,ns in enumerate(g)]


def summary(g):
    best,values=forced_values(g)
    res=defaultdict(list)
    for sig,v in zip(types(g),values):
        res[sig].append(v)
    return dict(n=len(g),best=best,features=[
        [*key,len(v),sum(x<best for x in v)] for key,v in sorted(res.items())])


def challenge(radius,*,compact=False):
    g=teaching_graph(radius,compact=compact)
    name="K" if compact else "H"
    t=pack(f"{name}-{radius}",[decorate(g)])
    taps=[a[2] for a in t.edges]
    other=reconstruct(taps)
    a,b=summary(g),summary(other)
    if a!=b:
        raise ValueError("scalar lift disagrees")
    p,_=compile_program(t,audit=True)
    validate(t,p)
    if t.direct-len(p["ops"])!=a["best"]:
        raise ValueError("wrong savings")
    return dict(radius=radius,taps=taps,values=a,program=p)


def suite(radius):
    f,_=teachers()
    return dict(radius=radius,F=[e[2] for e in f.edges],H=challenge(radius),
                H0=challenge(0),K=challenge(radius,compact=True))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/horizon.json"))
    p.add_argument("--radius",type=int,default=8)
    args=p.parse_args()
    obj=suite(args.radius)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    write(args.out,obj)
    for name in ("H","H0","K"):
        item=obj[name]
        print(name,len(item["taps"]),item["values"],len(item["program"]["ops"]))
