"""Turn a dyadic filter design into a small tree of integer inequalities."""
from functools import lru_cache
from itertools import combinations,product
from math import comb,gcd,factorial,prod
from fractions import Fraction as F
from pathlib import Path
import argparse
from .scan import check
from .signal import geometry,materialize,Spec,check_signal
from .bit_budget import cut,bounds
from .slices import Run,options,choose,meter
from .scan_search import read,save


def dot(u,v):
    return sum(x*y for x,y in zip(u,v,strict=True))


@lru_cache(maxsize=2048)
def determinant(matrix):
    if not matrix:
        return 1
    if len(matrix)==1:
        return matrix[0][0]
    # Small signed minors, cached independently of the optimization run.
    return sum(a*(-1)**i*determinant(tuple(row[:i]+row[i+1:] for row in matrix[1:]))
               for i,a in enumerate(matrix[0]) if a)


@lru_cache(maxsize=1024)
def inverse(matrix):
    d=determinant(matrix)
    if not d:
        return None
    n=len(matrix)
    rows=tuple(tuple((-1)**(i+j)*determinant(tuple(a[:i]+a[i+1:] for a in
                      matrix[:j]+matrix[j+1:])) for j in range(n)) for i in range(n))
    return d,rows


def dual(row,columns,weights,free,j,side):
    """An exact linear estimator of the desired coordinate at this endpoint."""
    fixed=[(-w if x<0 else w) if x else 0 for w,x in zip(weights,row)]
    zeros=[i for i,x in enumerate(row) if x==0]
    rest=[columns[i] for i in free if i!=j]
    for unknown in combinations(zeros,len(rest)):
        left=[i for i in zeros if i not in unknown]
        system=tuple(tuple(col[i] for i in unknown) for col in rest)
        inv=inverse(system)
        if inv is None:
            continue
        det,cofactors=inv
        for signs in product((1,-1),repeat=len(left)):
            q=fixed.copy()
            for i,s in zip(left,signs):
                q[i]=weights[i]*s
            rhs=[-dot(q,c) for c in rest]
            q=[a*abs(det) for a in q]
            for i,v in zip(unknown,cofactors):
                q[i]=dot(rhs,v)*(1 if det>0 else -1)
            if any(abs(q[i])>weights[i]*abs(det) for i in unknown):
                continue
            if side*dot(q,columns[j])<=0:
                continue
            check(all(dot(q,c)==0 for c in rest),"nonzero nuisance response")
            g=gcd(abs(det),*q)
            return [abs(det)//g]+[x//g for x in q]
    return None


def endpoint(g,columns,points,free,j,side):
    def key(item):
        v,pos,neg=item
        return side*F(v[1+j],v[0]),(pos|neg).bit_count()
    corner=max(key(x)[0] for x in points)
    for item in sorted(points,key=key,reverse=True):
        if key(item)[0]!=corner:
            break
        q=dual(item[0][-g.spec.n-1:],columns,g.spec.weights,free,j,side)
        if q is not None:
            return q
    raise ValueError("no dual sign pattern for this endpoint")


def proof(g,bits,actor="corner"):
    spec=g.spec
    s=spec.size
    hot=[materialize(spec,"center",[int(j==i) for i in range(s)],0) for j in range(s)]
    gain=2**(bits-1)
    stats=meter()

    def visit(points,free):
        axes=options(points,free,gain)
        if not axes:
            j=next(i for i in free if (lambda b:b[0]>b[1])(bounds(points,i,gain)))
        else:
            check(len(axes)>1,"requested lower depth is feasible")
            j=choose(actor,points,axes,gain).index
        lo,hi=bounds(points,j,gain)
        node=[j,endpoint(g,hot,points,free,j,-1),endpoint(g,hot,points,free,j,1),[]]
        rest=tuple(i for i in free if i!=j)
        for t in range(lo,hi+1):
            part=cut(points,spec.n,spec.k,s-len(free),gain,j,t,stats)
            node[-1].append(visit(part,rest))
        return node

    return visit(g.points,tuple(range(s))) if bits else None


def certification(g,answer,actor="corner"):
    spec=g.spec
    check_signal(spec,answer["x"],2**answer["bits"],g.limit)
    nodes=g.support
    w=spec.weights
    factors=[prod(i-j for j in nodes if j!=i) for i in nodes]
    samples=[]
    for t in range(spec.n+1):
        samples.append(str(sum(F((-1)**a*w[i]*prod(t-j for j in nodes if j!=i),d)
                               for a,(i,d) in enumerate(zip(nodes,factors)))))
    return dict(k=spec.k,n=spec.n,future=list(spec.future),noise=list(w),tolerance=spec.tolerance,
                real=str(g.real),support=list(nodes),dual=samples,bits=answer["bits"],
                numerator=answer["x"],proof=proof(g,answer["bits"],actor))


def certificates(out,panel=None):
    out.mkdir(exist_ok=True,parents=True)
    if panel is None:
        cases=read("results/bits/summary.json")["cases"]
        for name in cases:
            k,n=map(int,name.split("-"))
            g=geometry(Spec(k,n))
            record=read(Path("results/bits")/f"{k:02}-{n:02}.json")["trials"][-1]
            x=dict(bits=record["bits"],x=record["found"]["x"])
            data=certification(g,x)
            save(out/f"derivative-{k:02}-{n:02}.json",data)
            print(name,data["bits"],flush=True)
    else:
        for name in read(panel/"inputs.json")["cases"]:
            r=read(panel/(name+".json"))
            spec=Spec(**{k:tuple(v) if isinstance(v,list) else v for k,v in r["spec"].items()})
            g=geometry(spec)
            candidate=r["methods"]["learn-768-101"]["result"]
            if candidate is None:
                candidate=Run(g,"corner","middle").solve()["result"]
            data=certification(g,candidate)
            save(out/(name+".json"),data)
            print(name,data["bits"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--panel",type=Path)
    certificates(**vars(parser.parse_args()))
