"""Evaluation of frozen programs on closed face neighborhoods."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time_ns, perf_counter_ns
import argparse
import gzip
import json

from .core import ROOT
from .compress import write
from .boundary import schedule
from .cactus_compiler import emit
from .grow import materialize
from .grow_test import field,read
from .matrix import synthesize,validate
from .mesh import SOURCES,source,triangulate,dual,problem,line_graph


def canonical(tree):
    remaining=set(range(len(tree)))
    while len(remaining)>2:
        remaining-={v for v in remaining if len(remaining & tree[v])==1}
    def code(u,parent):
        return "("+''.join(sorted(code(v,u) for v in tree[u] if v!=parent))+")"
    return min(code(x,-1) for x in remaining)


def cover(tree,pairs):
    """Construct a vertex cover from an exact tree matching by alternating reachability."""
    color={0:0}
    stack=[0]
    while stack:
        u=stack.pop()
        for v in tree[u]:
            if v not in color:
                color[v]=1-color[u]
                stack.append(v)
    mate={i:j for a,b in pairs for i,j in ((a,b),(b,a))}
    left={v for v in color if not color[v]}
    reached=left-set(mate)
    stack=list(reached)
    while stack:
        v=stack.pop()
        for u in tree[v]-reached:
            if u not in mate:
                raise ValueError("augmenting path")
            reached.add(u)
            if mate[u] not in reached:
                reached.add(mate[u])
                stack.append(mate[u])
    return sorted((left-reached)|(reached-left))


def leaf(tree):
    g=list(map(set,tree))
    edges=[]
    todo=[v for v in range(len(g)) if len(g[v])==1]
    while todo:
        a=todo.pop()
        if len(g[a])!=1:
            continue
        b,=g[a]
        edges.append((min(a,b),max(a,b)))
        for v in sorted(g[b]):
            g[v].remove(b)
            if len(g[v])==1:
                todo.append(v)
        g[b].clear()
    return edges


def order(graph, name, model, reverse):
    g=list(map(set,graph))
    live=set(range(len(g)))
    chosen=[]
    while live:
        if model:
            scores=field(model,g)
        elif name=="first":
            scores=[0]*len(g)
        elif name=="minimum":
            scores=[-len(ns) for ns in g]
        elif name=="neighbor":
            scores=[(-len(ns),sum(len(g[j]) for j in ns)) for ns in g]
        else:
            raise ValueError(name)
        i=max(live,key=lambda v:(scores[v],v if reverse else -v))
        chosen.append(i)
        gone={i}|g[i]
        live.difference_update(gone)
        for u in gone:
            for v in g[u] & live:
                g[v].remove(u)
            g[u].clear()
    return chosen


def concise(p):
    return {key:p[key] for key in ("inputs","task","ops","out")}


def methods():
    seeds=ROOT/"checkpoints/research/101"
    frozen=ROOT/"checkpoints/frozen"
    return [("initial","graph",dict(weights=seeds/"start.af")),
            ("dense","graph",dict(weights=seeds/"dense.af")),
            ("final","graph",dict(weights=seeds/"echo.af")),
            ("local","local",dict(weights=frozen/"local.af")),
            ("frequency","greedy",{})]


def policies():
    d=read(ROOT/"results/growth")
    h=dict(source=materialize(d["source"]["initial_ids"][0]),eight=d["active"][0]["selected"],
           closure=d["selected"])
    if h["closure"]!=json.loads((ROOT/"model/boundary.json").read_bytes()):
        raise ValueError("policy mismatch")
    return dict(first=None, minimum=None, neighbor=None, **h)


def measure(scale,mode,cases,pol,meter):
    name=f"lake-{scale}-{mode}"
    jobs=[]
    records=[]
    for case in cases:
        v=case["vertices"]
        triangles=triangulate(v,mode)
        tree=dual(v,triangles)
        t=problem(tree,name+"-"+str(case["id"]))
        jobs.append(t)
        tiles,graph=line_graph(tree)
        candidates=[x[:2] for x in tiles]
        outputs={}
        def store(key,p,picks=None):
            validate(t,p)
            r=dict(cost=len(p["ops"]),program=concise(p))
            if picks is not None:
                if r["cost"]!=t.direct-len(picks):
                    raise ValueError("wrong savings")
                r.update(reuses=[list(candidates[u]) for u in picks])
            outputs[key]=r
        start=process_time_ns()
        chosen,counts=schedule(graph,pol["closure"])
        meter["compiled"]+=process_time_ns()-start
        store("compiled",emit(t,tiles,chosen),chosen)
        for method,model in pol.items():
            for reverse in [False,True]:
                key=method+("-reverse" if reverse else "")
                start=process_time_ns()
                chosen=order(graph,method,model,reverse)
                meter[key]+=process_time_ns()-start
                store(key,emit(t,tiles,chosen),chosen)
        records.append(dict(id=case["id"],name=case["name"],vertices=v,places=case["places"],faces=triangles,
                            adjacency=list(map(sorted,tree)),canonical=canonical(tree),direct=t.direct,
                            compiled_counts=counts,solutions=outputs))
    for name_,actor,options in methods():
        then=process_time_ns()
        programs=synthesize(jobs,actor,width=512,**options)
        meter[name_+"_dispatch"]+=process_time_ns()-then
        for t,row,p in zip(jobs,records,programs,strict=True):
            validate(t,p)
            row["solutions"][name_]=dict(cost=len(p["ops"]),program=concise(p),states=p["states"])
    # None of the frozen policies has any access to the answer key.
    for row,t in zip(records,jobs,strict=True):
        tree=list(map(set,row["adjacency"]))
        tiles,_=line_graph(tree)
        candidates=[x[:2] for x in tiles]
        start=process_time_ns()
        matching=leaf(tree)
        meter["leaf"]+=process_time_ns()-start
        lookup={p:i for i,p in enumerate(candidates)}
        witness=cover(tree,matching)
        program=emit(t,tiles,[lookup[p] for p in matching])
        validate(t,program)
        if len(witness)!=len(matching) or any(u not in witness and v not in witness for u,v in candidates):
            raise ValueError("bad matching certificate")
        row.update(minimum=t.direct-len(witness),cover=witness)
        row["solutions"]["leaf"]=dict(cost=len(program["ops"]),program=concise(program),reuses=matching)
        if any(v["cost"]<row["minimum"] for v in row["solutions"].values()):
            raise ValueError("certificate contradiction")
    return records


def summarize(rows):
    result=dict(meshes=len(rows),cells=sum(len(r["faces"]) for r in rows),
                direct=sum(r["direct"] for r in rows),optimum=sum(r["minimum"] for r in rows),
                triple_meshes=sum(any(len(a)==3 for a in r["adjacency"]) for r in rows),
                distinct_trees=len({r["canonical"] for r in rows}),
                different_depth=sum(r["solutions"]["eight"+suffix]["reuses"]!=
                    r["solutions"]["closure"+suffix]["reuses"] for r in rows for suffix in ("","-reverse")),
                methods={})
    for name in rows[0]["solutions"]:
        regret=[r["solutions"][name]["cost"]-r["minimum"] for r in rows]
        result["methods"][name]=dict(cost=result["optimum"]+sum(regret),exact=regret.count(0),
                                     max_excess=max(regret))
    return result


def save(output,obj):
    raw=(json.dumps(obj,separators=(",",":"),sort_keys=True,ensure_ascii=False)+"\n").encode()
    if not output.exists():
        with output.open("xb") as file:
            file.write(gzip.compress(raw,compresslevel=7,mtime=0))
    if gzip.decompress(output.read_bytes())!=raw:
        raise ValueError("output differs")
    return sha256(raw).hexdigest()


def evaluate(dest,timings=None):
    start,wall=process_time_ns(),perf_counter_ns()
    meter=Counter()
    dest.mkdir(parents=True,exist_ok=True)
    pol=policies()
    summary={"panels":{},"excluded":{},"digests":{}}
    allrows=[]
    for scale in SOURCES:
        cases,excluded=source(scale)
        summary["excluded"][scale]=excluded
        for mode in ["short","long"]:
            key=scale+"-"+mode
            rows=measure(scale,mode,cases,pol,meter)
            entry=summarize(rows)
            summary["panels"][key]=entry
            summary["digests"][key]=save(dest/(key+".json.gz"),rows)
            print(key,entry,flush=True)
            allrows.extend(rows)
    summary["combined"]=summarize(allrows)
    write(dest/"summary.json",summary)
    print("combined",summary["combined"],flush=True)
    log=dict(measured_cpu_ns=dict(meter),total_cpu_ns=process_time_ns()-start,
             elapsed_ns=perf_counter_ns()-wall)
    if timings:
        write(timings,log)
    print(log,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/mesh"))
    p.add_argument("--timings",type=Path)
    args=p.parse_args()
    evaluate(args.out,args.timings)
