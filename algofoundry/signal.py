"""Exact feasible filters for weighted derivative, forecast and aggregation tasks."""
from dataclasses import dataclass
from fractions import Fraction as F
from collections import deque
from math import comb,factorial,prod
from .scan import check
from .bit_budget import canonical


@dataclass(frozen=True)
class Spec:
    k:int
    n:int
    # Empty future means kth derivative divided by the grid scaling.
    # Otherwise sum the polynomial at the listed negative integer nodes.
    future:tuple=()
    noise:tuple=()
    tolerance:str="1/100"

    def __post_init__(self):
        check(type(self.k) is int and type(self.n) is int and 1<=self.k<self.n,
              "polynomial degree and last sample")
        check(type(self.future) is tuple and all(type(t) is int and t>0 for t in self.future),
              "future offsets must be positive integers")
        check(type(self.noise) is tuple and (not self.noise or
              len(self.noise)==self.n+1 and all(type(w) is int and w>0 for w in self.noise)),
              "one positive error bound per sample")
        check(F(self.tolerance)>0,"tolerance must be strictly positive")

    @property
    def weights(self):
        return self.noise or (1,)*(self.n+1)

    @property
    def moments(self):
        if not self.future:
            return tuple([0]*self.k+[1])
        return tuple(sum(comb(t+i-1,i) for t in self.future) for i in range(self.k+1))

    @property
    def base(self):
        g=self.moments
        return tuple((-1)**i*sum(g[j]*comb(j,i) for j in range(i,self.k+1))
                     for i in range(self.n+1))

    @property
    def size(self):
        return self.n-self.k

    def numerator(self,omitted):
        # Absolute value on the product of k monic linear factors.
        if not self.future:
            return factorial(self.k)
        return sum(prod(t+i for i in omitted) for t in self.future)


@dataclass
class Geometry:
    spec:Spec
    real:F
    limit:F
    support:tuple
    pivots:tuple
    near:tuple
    examined:int
    lines:int
    points:tuple


def exchange(spec):
    """Rational primal and dual certificate via alternating weighted interpolation."""
    k,n=spec.k,spec.n
    w=spec.weights
    nodes=[i*n//k for i in range(k+1)]
    trail=[]
    scale=factorial(n)
    while True:
        denominators=[prod(abs(t-j) for j in nodes if j!=t) for t in nodes]
        signed=[(-1)**k*w[t]*(scale//d) for d,t in zip(denominators,nodes)]
        for i,d in zip(nodes,denominators):
            check(scale%d==0,"nonintegral cardinal factor")
        primal=sum(w[t]*(scale//d)*spec.numerator(nodes[:i]+nodes[i+1:])
                   for i,(t,d) in enumerate(zip(nodes,denominators)))
        check(not trail or trail[-1][1]>primal,"exchange did not decrease weighted norm")
        trail.append((tuple(nodes),primal))
        largest=0
        slot=enter=None
        for x in range(n+1):
            if x in nodes:
                continue
            product=prod(x-i for i in nodes)
            value=sum(a*(product//(x-j)) for a,j in zip(signed,nodes))
            violation=abs(value)-w[x]*scale
            if violation>largest:
                largest=violation
                enter=x
                loc=sum(i<x for i in nodes)
                slot=loc if (-1)**loc*value>0 else loc-1
                check(0<=slot<=k,"wrong alternating orientation")
        if enter is None:
            return tuple(nodes),F(primal,scale),tuple(trail)
        nodes[slot]=enter


def supports(spec,first,limit):
    """BFS over all optimum and near-optimum interpolation supports."""
    k,n=spec.k,spec.n
    sites=set(range(n+1))
    scale=factorial(n)
    w=spec.weights
    box=[comb(n,i) for i in range(n+1)]
    todo=deque([first])
    visited=set()
    qualifying=[]
    cap=int(limit*scale)
    while todo:
        b=todo.popleft()
        if b in visited:
            continue
        visited.add(b)
        complement=sites.difference(b)
        norm=0
        for j,t in enumerate(b):
            numerator=spec.numerator(b[:j]+b[j+1:])
            norm+=w[t]*box[t]*prod(abs(t-i) for i in complement)*numerator
            if norm>cap:
                break
        if norm<=cap:
            qualifying.append(b)
            for i in sorted(complement):
                for j in range(k+1):
                    nxt=tuple(sorted(b[:j]+(i,)+b[j+1:]))
                    if nxt not in visited:
                        todo.append(nxt)
    check(qualifying,"lost optimum")
    return tuple(sorted(qualifying)),len(visited)


def ends(spec,nodes,limit):
    """Return both boundary signals on a k+2 node line, as integer ratios."""
    scale=factorial(spec.n)
    gaps=[0]+[(i-nodes[0])*spec.numerator(nodes[1:j]+nodes[j+1:])
              for j,i in enumerate(nodes) if j]
    check(all(u<v for u,v in zip(gaps,gaps[1:])),"nonmonotone crossing positions")
    factors=[scale//prod(abs(i-t) for t in nodes if i!=t) for i in nodes]
    w=[spec.weights[i]*a for i,a in zip(nodes,factors)]
    cap=limit*scale
    b=sum(t*y for t,y in zip(w,gaps))
    m=-sum(w)
    lo=(cap-b)/m
    hi=None
    for a,x in zip(w,gaps):
        m+=2*a
        b-=2*a*x
        if m<0:
            lo=max(lo,(cap-b)/m)
        elif m>0:
            v=(cap-b)/m
            hi=v if hi is None else min(hi,v)
        else:
            check(b<=cap,"empty constant segment")
    check(lo<=hi,"empty sublevel")
    for z in (lo,hi):
        denom=scale*z.denominator
        row=[0]*(spec.n+1)
        for j,i in enumerate(nodes):
            row[i]=(-1)**j*factors[j]*(z.numerator-z.denominator*gaps[j])
        check(sum(w*abs(a) for w,a in zip(spec.weights,row))*limit.denominator
              ==limit.numerator*denom,"missed norm boundary")
        yield row,denom


def axis_offsets(s,name):
    if name=="center":
        return [(s-1-j)//2 for j in range(s)]
    if name=="left":
        return [0]*s
    if name=="right":
        return [s-1-j for j in range(s)]
    if isinstance(name,tuple) and len(name)==s:
        check(all(type(h) is int and 0<=h<s-j for j,h in enumerate(name)),"invalid shifts")
        return list(name)
    raise ValueError("unknown chart")


def chart_coords(spec,offsets,row,denom):
    # The free polynomial in w=1+z. Shifted basis w^j (1-w)^h_j
    # is triangular with unit diagonal over the integers.
    s=spec.size
    base=spec.base
    a=[sum(comb(spec.k+j-i,spec.k)*(row[i]-denom*base[i]) for i in range(j+1))
       for j in range(s)]
    coeff=[sum((-1)**(i-j)*comb(i,j)*a[i] for i in range(j,s)) for j in range(s)]
    for j,h in enumerate(offsets):
        for t in range(1,h+1):
            coeff[j+t]-=(-1)**t*comb(h,t)*coeff[j]
    return coeff


def materialize(spec,chart,labels,gain):
    check(len(labels)==spec.size,"coordinate count")
    v=[a*gain for a in spec.base]
    for j,h in enumerate(axis_offsets(spec.size,chart)):
        for m in range(j+1):
            t=(-1)**h*comb(j,m)*labels[j]
            for i in range(spec.k+2):
                v[i+m+h]+=t*comb(spec.k+1,i)*(-1)**i
    return v


def check_signal(spec,x,gain,cap):
    check(len(x)==spec.n+1 and all(type(t) is int for t in x),"coefficients")
    for j,b in enumerate(spec.moments):
        check(sum(a*comb(i,j) for i,a in enumerate(x))==(-1)**j*b*gain,"wrong signal moment")
    check(sum(abs(a)*w for a,w in zip(x,spec.weights))<=cap*gain,"wrong noise budget")


def geometry(spec,chart="center"):
    first,real,path=exchange(spec)
    limit=real*(1+F(spec.tolerance))
    near,examined=supports(spec,first,limit)
    lines=sorted({tuple(sorted(b+(i,))) for b in near for i in range(spec.n+1) if i not in b})
    offsets=axis_offsets(spec.size,chart)
    pts=set()
    for nodes in lines:
        for row,denom in ends(spec,nodes,limit):
            y=chart_coords(spec,offsets,row,denom)
            pts.add(canonical((denom,*y,*row),spec.n))
    return Geometry(spec,real,limit,first,path,near,examined,len(lines),tuple(sorted(pts)))
