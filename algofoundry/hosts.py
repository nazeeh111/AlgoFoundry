"""Generate simple graphs and let the same generic learner find a separating tree.

No predicted size or properties of the construction enter separate().
Homomorphism counts are exact Python integers. The caller can use the
same functions on other small simple graphs.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import json
from .distinguish import Program,separate,expand
from .interaction import require


def network(m,aligned):
    require(type(m) is int and m>=1,"positive number of modules")
    rows=[]
    def group(size):
        first=len(rows)
        rows.extend([] for _ in range(size))
        return list(range(first,len(rows)))
    def link(x,y):
        rows[x].append(y)
        rows[y].append(x)
    previous=group(2)
    for j in range(m):
        a,b,c,d=group(4),group(2),group(2),group(4)
        if j==0:
            for i in range(2):
                link(previous[i],a[0])
                link(previous[i],a[i+2])
        else:
            for i,u in enumerate(previous):
                link(u,a[i//2])
                link(u,a[2+i%2])
        for i in range(4):
            link(a[i],b[i//2])
            link(c[i//2],d[i])
        for i in range(2):
            link(b[i],c[i])
        previous=d
    terminal=group(2)
    for i,u in enumerate(previous):
        link(u,terminal[i//2 if aligned else i%2])
    return [sorted(r) for r in rows]


def validate(rows):
    n=len(rows)
    for i,r in enumerate(rows):
        require(r==sorted(set(r)) and i not in r and 1<=len(r)<=3 and
                all(0<=j<n and i in rows[j] for j in r),"expected simple subcubic graph")
    colors={0:0}
    stack=[0]
    while stack:
        i=stack.pop()
        for j in rows[i]:
            if j not in colors:
                colors[j]=1-colors[i]
                stack.append(j)
            require(colors[i]!=colors[j],"odd cycle")
    require(len(colors)==n,"disconnected")
    return dict(n=n,edges=sum(map(len,rows))//2,degree=[sum(len(r)==k for r in rows)
            for k in range(1,4)],sides=sorted(Counter(colors.values()).values()))


def program(rows):
    def extension(x):
        return tuple(sum(x[i] for i in r) for r in rows)
    def multiply(x,y):
        return tuple(a*b for a,b in zip(x,y,strict=True))
    return Program((1,)*len(rows),extension,multiply,sum)


def refinement(g,h):
    n=len(g)
    joint=g+[[x+n for x in row] for row in h]
    colors=[0]*len(joint)
    history=[]
    for _ in range(len(joint)):
        table={}
        first=[]
        for v,r in enumerate(joint):
            code=(colors[v],tuple(sorted(colors[u] for u in r)))
            first.append(table.setdefault(code,len(table)))
        history.append(len(table))
        if Counter(first[:n])!=Counter(first[n:]):
            return history
        if len(set(colors))==len(table):
            return []
        colors=first
    raise AssertionError("too many refinements")


def explicit(m):
    # Rooted expression with two equal copies at each entrance and the cap.
    p=[-1,0]
    for _ in range(m):
        p=p+[v+len(p)-1 if v else 0 for v in p[1:]]
        p=[-1,0,1,2]+[v+4 for v in p]
    return p+[v+len(p)-1 if v else 0 for v in p[1:]]


def total(rows,p):
    unit,lift,mul=(1,)*len(rows),program(rows).lift,program(rows).join
    pending={}
    for v in range(len(p)-1,0,-1):
        state=pending.pop(v,unit)
        parent=p[v]
        pending[parent]=mul(pending.get(parent,unit),lift(state))
    return sum(pending.get(0,unit))


def solve(m):
    graphs=[network(m,f) for f in (False,True)]
    stats=list(map(validate,graphs))
    require(stats[0]==stats[1],"graph certificates")
    rounds=refinement(*graphs)
    answer=separate(*map(program,graphs))
    require(answer["different"],"no distinguishing tree")
    # Preserve the difference as a power of two and a digest for large counts.
    delta=answer["values"][1]-answer["values"][0]
    require(delta>0 and delta&(delta-1)==0,"unexpected gap")
    gap=delta.bit_length()-1
    digest=[sha256(x.to_bytes((x.bit_length()+7)//8,"big")).hexdigest() for x in answer["values"]]
    if m<=6:
        p=expand(answer)
        q=explicit(m)
        require(answer["values"]==[total(g,p) for g in graphs],"invalid DAG expansion")
        require([total(g,q) for g in graphs]==answer["values"],"different analytic witness")
    if max(x.bit_length() for x in answer["values"])>=4000:
        del answer["values"]
    return dict(m=m,hosts=graphs,stats=stats[0],refinement=rounds,answer=answer,
                gap_exponent=gap,count_digests=digest)


def run(limit,out,costs):
    out.parent.mkdir(parents=True,exist_ok=True)
    start,elapsed=process_time(),perf_counter()
    items=[]
    for m in range(1,limit+1):
        x=solve(m)
        h=x["answer"]
        print(m,x["stats"]["n"],h["order"],len(h["nodes"]),h["tested"],
              len(x["refinement"]),x["gap_exponent"],flush=True)
        items.append(x)
    with out.open("x") as f:
        f.write(json.dumps(items,sort_keys=True,separators=(",",":"))+"\n")
    if costs:
        with costs.open("x") as f:
            json.dump(dict(cpu=process_time()-start,elapsed=perf_counter()-elapsed),f)
            f.write("\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit",type=int,default=5)
    parser.add_argument("--out",type=Path,default=Path("build/hosts.json"))
    parser.add_argument("--costs",type=Path)
    opts=parser.parse_args()
    run(opts.limit,opts.out,opts.costs)
