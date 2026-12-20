"""Exact dyadic approximation to a rational minimax differentiation formula."""
from collections import deque
from fractions import Fraction as F
from math import comb,factorial,prod,gcd
from pathlib import Path
from time import perf_counter,process_time
import argparse
from .scan import check
from .scan_search import save,read

PLAN="5289a561eda3af0afb3407eb95fc8c2e48d16a87"
TOLERANCE=F(101,100)


def near_sets(k,r,real):
    first=tuple(real["path"][-1]["nodes"])
    scale=factorial(r)//factorial(k)
    limit=F(real["path"][-1]["norm"])*TOLERANCE*scale
    grid=set(range(r+1))
    binomial=[comb(r,i) for i in range(r+1)]
    def size(nodes):
        missing=grid.difference(nodes)
        return sum(binomial[i]*prod(abs(i-j) for j in missing) for i in nodes)
    frontier=deque([first])
    near=[]
    tried=set()
    while frontier:
        nodes=frontier.popleft()
        if nodes in tried:
            continue
        tried.add(nodes)
        if size(nodes)>limit:
            continue
        near.append(nodes)
        for j in sorted(grid.difference(nodes)):
            for i in nodes:
                replacement=tuple(sorted((set(nodes)-{i})|{j}))
                if replacement not in tried:
                    frontier.append(replacement)
    check(bool(near),"empty real optimum")
    return sorted(near),len(tried),limit


def endpoints(nodes,r,limit):
    # Common scaling by r!/k!. The norm on the line is a weighted
    # absolute sum in the interpolation parameter.
    weights=[factorial(r)//prod(abs(i-j) for j in nodes if j!=i) for i in nodes]
    m=-sum(weights)
    b=sum(i*w for i,w in zip(nodes,weights))
    lo=(limit-b)/m
    hi=None
    for i,w in zip(nodes,weights):
        m+=2*w
        b-=2*i*w
        if m<0:
            lo=max(lo,(limit-b)/m)
        elif m>0:
            t=(limit-b)/m
            hi=t if hi is None else min(hi,t)
        else:
            check(b<=limit,"inconsistent interpolation bound")
    check(lo<=hi,"empty line section")
    return weights,lo,hi


def coords(k,r,x,norm):
    # Coefficients of (P/(1-z)^k - C)/(1-z), at z=-1.
    s=r-k
    tau=[sum(comb(k+j-i,k)*x[i] for i in range(j+1))-norm for j in range(s)]
    return tuple(sum((-1)**(i-j)*comb(i,j)*tau[i] for i in range(j,s)) for j in range(s))


def vertices(k,r,real):
    near,tried,limit=near_sets(k,r,real)
    supports={tuple(sorted((*v,i))) for v in near for i in range(r+1) if i not in v}
    points=set()
    for nodes in sorted(supports):
        weights,lo,hi=endpoints(nodes,r,limit)
        for t in (lo,hi):
            row=[0]*(r+1)
            div=factorial(r)//factorial(k)*t.denominator
            for j,(i,w) in enumerate(zip(nodes,weights)):
                row[i]=(-1)**(1+j)*w*(i*t.denominator-t.numerator)
            check(sum(map(abs,row))*limit.denominator==limit.numerator*t.denominator,
                  "off the norm boundary")
            v=coords(k,r,row,div)
            points.add(canonical((div,*v,*row),r))
    return near,tried,len(supports),sorted(points)


def canonical(v,r):
    # A homogeneous point (denominator, integer coordinates, signal),
    # followed by two support masks. The gain has been divided out.
    g=gcd(*v)
    a=tuple(t//g for t in v)
    x=a[-r-1:]
    return a,sum(1<<j for j,t in enumerate(x) if t>0),sum(1<<j for j,t in enumerate(x) if t<0)


def cut(vertices,r,k,depth,gain,index,label,counters):
    # An edge has compatible signs and needs at most rank+2 coordinates.
    # Supersets of edges are fine: all interpolated points remain feasible.
    plus=[]
    minus=[]
    result=set()
    for pt in vertices:
        v=pt[0]
        diff=gain*v[index+1]-label*v[0]
        if not diff:
            result.add(pt)
        elif diff>0:
            plus.append((diff,*pt))
        else:
            minus.append((-diff,*pt))
    counters["pairs"]+=len(plus)*len(minus)
    for a,v,s,t in plus:
        for b,w,u,z in minus:
            if s&z or t&u or (s|t|u|z).bit_count()>k+depth+3:
                continue
            result.add(canonical(tuple(b*x+a*y for x,y in zip(v,w)),r))
            counters["blends"]+=1
    check(result,"lost a nonempty section")
    counters["sections"]+=1
    counters["largest"]=max(counters["largest"],len(result))
    return sorted(result)


def reconstruct(k,r,gain,labels):
    base=[(-1)**i*comb(k,i)*gain for i in range(r+1)]
    diff=[(-1)**i*comb(k+1,i) for i in range(r+1)]
    for t in labels:
        base=[a+t*b for a,b in zip(base,diff)]
        diff=[a+b for a,b in zip(diff,[0]+diff)]
    return base


def bounds(points,j,gain):
    lo=None
    hi=None
    for row,_,_ in points:
        val=gain*row[1+j]
        lower=-((-val)//row[0])
        upper=val//row[0]
        lo=lower if lo is None else min(lo,lower)
        hi=upper if hi is None else max(hi,upper)
    return lo,hi


def center(lo,hi):
    mid=(lo+hi)//2
    for i in range(hi-lo+1):
        yield mid-(i//2) if i%2==0 else mid+(i+1)//2


def solve(k,r,points,limit,bits):
    gain=2**bits
    s=r-k
    stats=dict(largest=len(points),visited=[0]*s,pairs=0,blends=0,sections=0,terminal=0)
    labels=[0]*s
    def branch(pts,free):
        d=s-len(free)
        stats["visited"][d]+=1
        axis=[]
        for j in free:
            l,u=bounds(pts,j,gain)
            if l>u:
                return None
            axis.append((u-l,j,l,u))
        _,j,lo,hi=min(axis)
        rest=tuple(i for i in free if i!=j)
        for t in center(lo,hi):
            labels[j]=t
            if not rest:
                x=reconstruct(k,r,gain,labels)
                stats["terminal"]+=1
                check(sum(map(abs,x))<=limit*gain,"incorrect line interval")
                return dict(x=x,coordinates=labels.copy())
            sliced=cut(pts,r,k,d,gain,j,t,stats)
            result=branch(sliced,rest)
            if result is not None:
                return result
        return None
    found=branch(points,tuple(range(s)))
    box=[list(bounds(points,j,gain)) for j in range(s)]
    return dict(bits=bits,found=found,stats=stats,box=box,
                rectangle=prod(max(0,b-a+1) for a,b in box))


def find(k,r,real):
    near,tried,count,points=vertices(k,r,real)
    value=F(real["path"][-1]["norm"])
    limit=TOLERANCE*value
    trials=[]
    for a in range(0,64):
        row=solve(k,r,points,limit,a)
        trials.append(row)
        if row["found"] is not None:
            break
    check(trials[-1]["found"] is not None,"unresolved within the search budget")
    return dict(k=k,r=r,near=[list(z) for z in near],tried=tried,lines=count,
                points=[list(v) for v,_,_ in points],
                real=str(value),limit=str(limit),trials=trials)


def run(out,cost,resume=False):
    refs=read("results/real-stencils.json")["real_certificates"]
    out.mkdir(parents=True,exist_ok=resume)
    if cost:
        cost.mkdir(parents=True,exist_ok=resume)
    records={}
    for k,r in sorted(tuple(map(int,t.split("-"))) for t in refs):
        ident=f"{k}-{r}"
        path=f"{k:02}-{r:02}.json"
        if resume and (out/path).exists() and (not cost or (cost/path).exists()):
            data=read(out/path)
        else:
            cpu,wall=process_time(),perf_counter()
            data=find(k,r,refs[ident])
            price=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall)
            save(out/path,data)
            if cost:
                save(cost/path,price)
        rows=data["trials"]
        yes=rows[-1]
        records[ident]=dict(bits=yes["bits"],norm=sum(map(abs,yes["found"]["x"])),
                            sections=sum(u["stats"]["sections"] for u in rows),
                            blends=sum(u["stats"]["blends"] for u in rows),
                            rectangle=sum(u["rectangle"] for u in rows),
                            previous=rows[-2]["rectangle"] if len(rows)>1 else None)
        print(ident,records[ident],flush=True)
    save(out/"summary.json",dict(plan=PLAN,limit=str(TOLERANCE),cases=records))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
