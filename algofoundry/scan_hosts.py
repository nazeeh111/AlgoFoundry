"""Build uncolored graph pairs from selected signed histograms, then count maps.

No teacher or learned program is used to evaluate the constructed graphs.
The quotient is derived from physical neighborhoods and checked vertex by
vertex. At a terminal group split off the vertex whose edge can move.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json
from .distinguish import Program,separate
from .hosts import program,refinement,validate
from .scan import check
from .scan_search import read,save,derive


def populations(entry,k):
    v=entry["primitive"]
    check(all(entry[t]==z for t,z in derive(v,k).items()),"invalid histogram certification")
    positive=[max(x,0)*entry["scale"] for x in v]
    negative=[max(-x,0)*entry["scale"] for x in v]
    delta=entry["delta"]
    for row in (positive,negative):
        row[0 if delta>=0 else -1]+=abs(delta)
        check(2*sum(i*y for i,y in enumerate(row))==entry["r"]*sum(row),"degree imbalance")
    check(sum(positive)==sum(negative)>0,"group size")
    return positive,negative


def network(entry,k,m,aligned):
    check(1<=m<=3 and 2<=k<=14,"graph evaluation envelope")
    populations_by_sign=populations(entry,k)
    r=entry["r"]
    graph=[]
    block=[]
    sizes=[]
    def group(n):
        start=len(graph)
        if n:
            block.extend([len(sizes)]*n)
            sizes.append(n)
            graph.extend([] for _ in range(n))
        return list(range(start,start+n))
    def link(u,v):
        graph[u].append(v)
        graph[v].append(u)
    def balanced(vertices,source,d):
        check(d*len(vertices)%len(source)==0,"fractional incidence")
        for count,u in enumerate(vertices):
            for j in range(count*d,(count+1)*d):
                link(u,source[j%len(source)])
    incoming=[group(r)]
    for stage in range(m):
        middle=[[group(n) for n in counts] for counts in populations_by_sign]
        if stage==m-1:
            relay=[group(1)+group(r-1) for _ in range(2)]
        else:
            relay=[group(r),group(r)]
        for sign in range(2):
            for j,vertices in enumerate(middle[sign]):
                balanced(vertices,incoming[0],j)
                if stage:
                    balanced(vertices,incoming[1],r-j)
                for u in vertices:
                    for v in relay[sign]:
                        link(u,v)
        incoming=relay
    terminal=[group(1)[0],group(1)[0]]
    for sign,vertices in enumerate(incoming):
        for i,v in enumerate(vertices):
            link(v,terminal[sign if aligned or i else 1-sign])
    for row in graph:
        row.sort()
    return graph,block,sizes


def digest(graph):
    value=sha256()
    for row in graph:
        value.update((" ".join(map(str,row))+"\n").encode())
    return value.hexdigest()


def structure(graph,entry,m):
    r=entry["r"]
    n=r+2+m*entry["cost"]
    check(len(graph)==n,"graph order")
    side={0:0}
    queue=[0]
    for i in queue:
        row=graph[i]
        check(row and row==sorted(set(row)) and i not in row,"simple loops")
        for j in row:
            if j not in side:
                side[j]=1-side[i]
                queue.append(j)
            check(side[j]!=side[i],"odd cycle")
    check(len(side)==n,"graph connectedness")
    return dict(n=n,edges=sum(map(len,graph))//2,maximum=max(map(len,graph)),
                degree=sorted(Counter(map(len,graph)).items()))


def aggregate(graph,block,sizes):
    quotient=[None]*len(sizes)
    for i,row in enumerate(graph):
        terms=tuple(sorted(Counter(block[j] for j in row).items()))
        q=block[i]
        if quotient[q] is None:
            quotient[q]=terms
        else:
            check(quotient[q]==terms,"nonconstant group counts")
    for i,row in enumerate(quotient):
        for j,count in row:
            check(sizes[i]*count==sizes[j]*dict(quotient[j])[i],"asymmetric incidence")
    def extend(x):
        return tuple(sum(a*x[j] for j,a in row) for row in quotient)
    def join(x,y):
        return tuple(u*v for u,v in zip(x,y))
    def total(x):
        return sum(u*v for u,v in zip(x,sizes))
    return Program((1,)*len(sizes),extend,join,total)


def witness(model,k,m):
    state=model.lift(model.unit)
    for _ in range(m):
        state=model.lift(model.lift(tuple(x**k for x in state)))
    return model.observe(model.join(state,state))


def big(n):
    check(n>0,"positive integer expected")
    return dict(bits=n.bit_length(),sha256=sha256(n.to_bytes((n.bit_length()+7)//8,"big")).hexdigest())


def case(entry,k,m):
    hist=populations(entry,k)
    gap=sum((a-b)*i**k for i,(a,b) in enumerate(zip(*hist)))
    signal=1
    t=1
    for _ in range(m):
        t=k*t+2
        signal=gap*signal**k
    predicted=2*t+1
    data=[]
    reduced=[]
    raw=[]
    scores=[]
    for aligned in (False,True):
        graph,block,sizes=network(entry,k,m,aligned)
        stats=structure(graph,entry,m)
        model=aggregate(graph,block,sizes)
        score=witness(model,k,m)
        if len(graph)<=256:
            check(witness(program(graph),k,m)==score,"full graph replay")
        if len(graph)<=40:
            raw.append(graph)
        data.append(dict(graph_sha256=digest(graph),stats=stats,classes=len(sizes),answer=big(score)))
        reduced.append(model)
        scores.append(score)
        del graph,block,sizes
    check(data[0]["stats"]==data[1]["stats"],"degree sequence")
    delta=scores[1]-scores[0]
    check(delta==2*(entry["r"]-1)*signal**2,"wrong predicted gap")
    result=dict(k=k,modules=m,entry=entry,order=predicted,degree=k+1,
                gap=big(delta),graphs=data,amplitude=gap)
    if m==1 or k<=4:
        report=separate(*reduced)
        check(report["different"] and report["order"]==predicted,"shorter tree")
        result["reduced_search"]=report
    if raw:
        report=separate(*map(program,raw))
        check(report["different"] and report["order"]==predicted,"raw search")
        result["raw_search"]=report
        result["rounds"]=refinement(*raw)
    return result


def winners(entry):
    found={}
    for name in ("unlimited","adaptive","steps","impulse","saturated","step-1","direct"):
        v=entry[name]
        if v and v["cost"]==min(c["cost"] for c in entry.values() if c):
            key=tuple(v["primitive"])
            if key not in found:
                found[key]=(name,v)
    return list(found.values())


def run(root,out,costs=None,resume=False):
    report=read(root/"summary.json")
    out.mkdir(exist_ok=resume,parents=True)
    signature=sha256((root/"summary.json").read_bytes()+Path(__file__).read_bytes()).hexdigest()
    if any(out.iterdir()):
        check(resume and (out/"inputs.json").exists(),"missing manifest")
    save(out/"inputs.json",dict(sha256=signature))
    if costs:
        costs.mkdir(parents=True,exist_ok=resume)
    summary={}
    for key in sorted(map(int,report)):
        for name,entry in winners(report[str(key)]):
            for m in range(1,4):
                tag=f"{key:02}-{name}-{m}"
                path=out/(tag+".json")
                if not path.exists():
                    a,b=process_time(),perf_counter()
                    record=case(entry,key,m)
                    if costs:
                        save(costs/path.name,dict(cpu=process_time()-a,elapsed=perf_counter()-b))
                    save(path,record)
                record=read(path)
                check(record["entry"]==entry and record["k"]==key and record["modules"]==m,"wrong case")
                summary[tag]=[record["graphs"][0]["stats"]["n"],record["order"],record["degree"]]
                print(tag,*summary[tag],flush=True)
    save(out/"summary.json",summary)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/scan-search"))
    p.add_argument("--out",type=Path,default=Path("build/scan-graphs"))
    p.add_argument("--costs",type=Path)
    p.add_argument("--resume",action="store_true")
    p.add_argument("--example",nargs=2,type=int,metavar=("K","MODULES"))
    opt=p.parse_args()
    if opt.example:
        k,m=opt.example
        name,row=winners(read(opt.root/"summary.json")[str(k)])[0]
        check(not opt.out.exists(),"choose a fresh output file")
        save(opt.out,dict(k=k,modules=m,method=name,solution=row,
                          hosts=[network(row,k,m,flag)[0] for flag in (False,True)]))
    else:
        run(opt.root,opt.out,opt.costs,opt.resume)
