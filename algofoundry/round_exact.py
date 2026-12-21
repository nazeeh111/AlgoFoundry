"""Exact reference and lower proofs for polynomial filters with an optional gap."""
from collections import deque
from dataclasses import dataclass,asdict
from fractions import Fraction as F

from .round_space import exchange,interval,cardinal,motion
from .bit_budget import bounds,canonical,cut
from .slices import meter,choose,options,closest
from .noise_proof import endpoint
from .scan import check


@dataclass(frozen=True)
class Region:
    spec:object
    real:F
    limit:F
    support:tuple
    points:tuple
    bases:int
    edges:int
    simple:bool


def polytope(opt,force=False):
    """Use only the 2s axis endpoints if the dual bound certifies completeness."""
    spec=opt.spec
    D=opt.denominator
    budget=opt.limit*D
    points=set()
    lines=set()

    def endpoints(support,row,i,step):
        line=tuple(sorted((*support,i)))
        if line in lines:
            return
        lines.add(line)
        lo,hi=interval(row,step,spec.weights,budget)
        for u in (lo,hi):
            d=u.denominator
            x=tuple(d*a+u.numerator*b for a,b in zip(row,step))
            check(spec.norm(x)==d*budget,"wrong boundary")
            v=spec.coordinates(x,d*D)
            check(spec.construct(v,d*D)==x,"off chart")
            points.add(canonical((d*D,*v,*x),spec.n))
        return lo,hi

    sharp=True
    for i,v in opt.directions:
        lo,hi=endpoints(opt.support,opt.row,i,v)
        # The signed lower bound equals the true norm on both rays
        # iff these endpoints reach the outer cross-polytope too.
        for t in (lo,hi):
            lower=abs(t)*D*spec.weights[i]-t*opt.dual[i]
            sharp=sharp and lower==budget-spec.norm(opt.row)
    explored=1
    if force or not sharp:
        todo=deque([opt.support])
        seen=set()
        while todo:
            b=todo.popleft()
            if b in seen:
                continue
            seen.add(b)
            row,scales=cardinal(spec,b,D)
            if spec.norm(row)>budget:
                continue
            for i in range(spec.n+1):
                if i in b:
                    continue
                if tuple(sorted(b+(i,))) not in lines:
                    endpoints(b,row,i,motion(spec,b,scales,i,D))
                for j in range(len(b)):
                    nxt=tuple(sorted(b[:j]+(i,)+b[j+1:]))
                    if nxt not in seen:
                        todo.append(nxt)
        explored=len(seen)
    return Region(spec,opt.real,opt.limit,opt.support,tuple(sorted(points)),
                  explored,len(lines),sharp)


class Stop(Exception):
    pass


# Checked between complete slices. The proof construction is separately recorded.
LIMITS=dict(sections=4096,pairs=1_000_000,blends=100_000)


def threshold(g,actor="corner",fast=None,limits=LIMITS,max_bits=80):
    spec=g.spec
    s=spec.size
    m=meter()
    pilot=[]
    rows=[]

    def section(points,free,coords,C,axes=None):
        if any(m[k]>=v for k,v in limits.items()):
            raise Stop
        m["visited"]+=1
        legal=options(points,free,C,m) if axes is None else axes
        if not legal:
            m["dead"]+=1
            return None
        if len(legal)==1:
            axis=legal[0]
        else:
            m["decisions"]+=1
            m["comparisons"]+=len(legal)
            axis=choose(actor,points,legal,C)
        j=axis.index
        rest=tuple(z for z in free if z!=j)
        for value in closest(points,axis,C,(axis.high+axis.low)*.5):
            coords[j]=value
            if not rest:
                m["terminal"]+=1
                x=spec.construct(coords,C)
                check(spec.test(x,C)<=C*g.limit,"failed exact section")
                return dict(x=x,coords=tuple(coords))
            child=cut(points,spec.n,spec.k,s-len(free),C,j,value,m)
            answer=section(child,rest,coords,C)
            if answer is not None:
                return answer
        return None

    for a in range(max_bits+1):
        gain=1<<a
        before=m.copy()
        free=tuple(range(s))
        legal=options(g.points,free,gain,m)
        if legal and fast is not None:
            attempt=fast(gain)
            check(spec.test(attempt["x"],gain)==attempt["cost"] and
                  attempt["success"]==(attempt["cost"]<=gain*g.limit),"bad one-pass record")
            pilot.append(dict(bits=a,success=attempt["success"],order=attempt["order"]))
            if attempt["success"]:
                return dict(status="success",bits=a,via="proposal",work=m,rows=rows,
                            proposals=pilot,x=attempt["x"],coords=attempt["coords"])
        try:
            v=section(g.points,free,[0]*s,gain,legal)
        except Stop:
            return dict(status="cap",bits=None,work=m,proposals=pilot,rows=rows)
        rows.append(dict(bits=a,open=bool(legal),work=m["sections"]-before["sections"]+
                         m["blends"]-before["blends"]))
        if v is not None:
            return dict(status="success",bits=a,via="exact",work=m,proposals=pilot,
                        rows=rows,**v)
    return dict(status="bits",bits=None,work=m,proposals=pilot,rows=rows)


def lower(g,bits,actor="corner"):
    check(bits>=0,"negative precision")
    if bits==0:
        return None
    C=1<<(bits-1)
    spec=g.spec
    s=spec.size
    columns=spec.columns
    stats=meter()

    def visit(points,free):
        axes=options(points,free,C)
        if axes:
            check(len(axes)>1,"claimed infeasible gain is feasible")
            j=choose(actor,points,axes,C).index
        else:
            j=next(t for t in free if (lambda a,b:a>b)(*bounds(points,t,C)))
        lo,hi=bounds(points,j,C)
        left=endpoint(g,columns,points,free,j,-1)
        right=endpoint(g,columns,points,free,j,1)
        rest=tuple(i for i in free if i!=j)
        children=[]
        for value in range(lo,hi+1):
            child=cut(points,spec.n,spec.k,s-len(free),C,j,value,stats)
            children.append(visit(child,rest))
        return [j,left,right,children]

    return visit(g.points,tuple(range(spec.size)))


def certificate(opt,g,solution,actor="corner"):
    bits=solution["bits"]
    check(g.spec==opt.spec and solution["status"]=="success","solution not available")
    D=opt.denominator
    return dict(spec=asdict(opt.spec),real=str(opt.real),row=[str(F(x,D)) for x in opt.row],
                dual=[str(F(x,D)) for x in opt.dual],bits=bits,x=list(solution["x"]),
                tree=lower(g,bits,actor))


def solve(spec):
    opt=exchange(spec)
    g=polytope(opt)
    trial=threshold(g)
    return certificate(opt,g,trial)
