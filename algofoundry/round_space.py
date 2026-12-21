"""Integer charts and exact local geometry for polynomial signal formulas.

Positions index observations in array order. Site labels may skip one
integer. A request fixes k+1 independent moments of n+1 coefficients.
The s=n-k real degrees of freedom need no knowledge of a dyadic solution.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cached_property
from math import comb, factorial, prod
from .scan import check


def mul(a,b):
    v=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b):
                v[i+j]+=x*y
    return tuple(v)


def shifted(poly,j,n):
    check(0<=j<=n+1-len(poly),"polynomial does not fit")
    return (0,)*j+tuple(poly)+(0,)*(n+1-j-len(poly))


def choose_basis(size):
    for j in range(size):
        h=(size-1-j)//2
        yield shifted([(-1)**h*comb(j,i) for i in range(j+1)],h,size-1)


def recover(poly):
    s=len(poly)
    y=[sum((-1)**(i-j)*comb(i,j)*poly[i] for i in range(j,s)) for j in range(s)]
    for j in range(s):
        h=(s-1-j)//2
        for t in range(1,h+1):
            y[j+t]-=(-1)**t*comb(h,t)*y[j]
    return y


@dataclass(frozen=True)
class Request:
    family:str
    k:int
    size:int
    lag:int=0
    noise:tuple=()
    tolerance:str="1/100"

    def __post_init__(self):
        check(self.family in ("derivative","forecast","block","change","missing"),"family")
        check(all(type(u) is int and u>0 for u in (self.k,self.size)),"dimensions")
        check(type(self.lag) is int and
              ((self.family=="missing" and 1<=self.lag<=self.size) or
               (self.family=="change" and self.lag>=1) or
               (self.family in ("derivative","forecast","block") and not self.lag)),"lag")
        check(type(self.noise) is tuple and
              (not self.noise or (len(self.noise)==self.n+1 and
              all(type(w) is int and w>=1 for w in self.noise))),"reading bounds")
        check(isinstance(self.tolerance,str) and F(self.tolerance)>0,"slack")

    @classmethod
    def parse(cls,row):
        return cls(**dict(row,noise=tuple(row.get("noise",()))))

    @property
    def n(self):
        return self.k+self.size

    @cached_property
    def sites(self):
        if self.family=="missing":
            return tuple(i for i in range(self.n+2) if i!=self.lag)
        return tuple(range(self.n+1))

    @cached_property
    def weights(self):
        return self.noise or (1,)*(self.n+1)

    @cached_property
    def powers(self):
        if self.family=="missing":
            return tuple(self.lag**i for i in range(self.k+1))
        if self.family=="change":
            d=self.lag
            return tuple((-d)**i-(1-d)**i for i in range(self.k+1))
        if self.family=="derivative":
            return (0,)*self.k+((-1)**self.k*factorial(self.k),)
        labels=(1,) if self.family=="forecast" else (1,2,3)
        return tuple(sum((-t)**i for t in labels) for i in range(self.k+1))

    @cached_property
    def difference(self):
        return tuple((-1)**i*comb(self.k+1,i) for i in range(self.k+2))

    @cached_property
    def base(self):
        # Integer particular solution for gain one.
        row=[0]*(self.n+1)
        if self.family=="missing":
            full=list(shifted(self.difference,self.lag,self.n+1))
            check(full.pop(self.lag)==1,"missing pivot")
            return tuple(-v for v in full)
        if self.family=="derivative":
            return tuple((-1)**i*comb(self.k,i) for i in range(self.n+1))
        def binomial(t,j):
            return comb(t+j-1,j) if t else int(j==0)
        for j in range(self.k+1):
            if self.family=="change":
                g=binomial(self.lag,j)-binomial(self.lag-1,j)
            else:
                g=1 if self.family=="forecast" else sum(binomial(t,j) for t in (1,2,3))
            for i in range(j+1):
                row[i]+=(-1)**i*g*comb(j,i)
        return tuple(row)

    @cached_property
    def quotient(self):
        s=self.size
        if self.family!="missing":
            return tuple(choose_basis(s))
        # (1-z)^(k+1) Q must vanish at the missing coefficient p. Make
        # s-p centered columns on the tail and p more at y=1+z order s-p.
        p=self.lag
        columns=[shifted(v,p+1,s) for v in choose_basis(s-p)]
        y=tuple(comb(s-p,j) for j in range(s-p+1))
        f=mul(self.difference,y)
        for i in range(p):
            a,b=shifted(y,i,s),shifted(y,p,s)
            coefficient=f[p-i] if p-i<len(f) else 0
            columns.append(tuple(u-coefficient*v for u,v in zip(a,b)))
        return tuple(columns)

    @cached_property
    def columns(self):
        out=[]
        for q in self.quotient:
            h=list(mul(self.difference,q))
            if self.family=="missing":
                check(h.pop(self.lag)==0,"response leakage")
            out.append(tuple(h))
        return tuple(out)

    def construct(self,coords,gain):
        check(len(coords)==self.size,"dimension")
        return tuple(gain*a+sum(c*v for c,v in zip(coords,row))
                     for a,row in zip(self.base,zip(*self.columns),strict=True))

    def coordinates(self,x,gain):
        # Divide the difference by (1-z)^(k+1) via its power series.
        y=[a-gain*b for a,b in zip(x,self.base,strict=True)]
        p=self.lag if self.family=="missing" else 0
        if p:
            y.insert(p,0)
        s=self.size
        coeff=[sum(comb(self.k+j-i,self.k)*y[i] for i in range(j+1))
               for j in range(s+int(p>0))]
        last=[]
        if p:
            for i,col in enumerate(self.quotient[s-p:]):
                v=coeff[i]
                last.append(v)
                coeff=[a-v*b for a,b in zip(coeff,col)]
            check(not any(coeff[:p+1]),"cannot eliminate missing coefficient")
            coeff=coeff[p+1:]
        return tuple(recover(coeff)+last)

    def monic(self,roots):
        # Lagrange numerator. The degree of the product is k.
        if self.family=="missing":
            return prod(self.lag-t for t in roots)
        if self.family=="change":
            d=self.lag
            return prod(-d-t for t in roots)-prod(1-d-t for t in roots)
        if self.family=="derivative":
            return self.powers[-1]
        return sum(prod(-t-i for i in roots) for t in ((1,) if self.family=="forecast" else (1,2,3)))

    def norm(self,row):
        return sum(w*abs(v) for w,v in zip(self.weights,row,strict=True))

    def test(self,row,gain):
        check(type(gain) is int and gain>0 and len(row)==self.n+1 and
              all(type(x) is int for x in row),"integer signal")
        check(all(sum(x*t**j for t,x in zip(self.sites,row))==gain*power
                  for j,power in enumerate(self.powers)),"signal moments")
        return self.norm(row)


def cardinal(spec,nodes,scale):
    """All coefficients are multiplied by one common factorial."""
    sites=spec.sites
    grid=[sites[i] for i in nodes]
    factors=[]
    row=[0]*(spec.n+1)
    for j,i in enumerate(nodes):
        d=prod(grid[j]-x for x in grid if x!=grid[j])
        check(scale%d==0,"cardinal denominator")
        factors.append(scale//d)
        row[i]=factors[-1]*spec.monic(grid[:j]+grid[j+1:])
        check(row[i]!=0,"degenerate functional")
    return tuple(row),tuple(factors)


def motion(spec,nodes,multipliers,i,scale):
    """Signal change per unit of reading i, multiplied by scale."""
    point=spec.sites[i]
    product=prod(point-spec.sites[j] for j in nodes)
    v=[0]*(spec.n+1)
    v[i]=scale
    for j,m in zip(nodes,multipliers):
        v[j]=-m*(product//(point-spec.sites[j]))
    return tuple(v)


@dataclass
class Optimum:
    spec:Request
    support:tuple
    denominator:int
    row:tuple
    dual:tuple
    path:tuple
    directions:tuple

    @property
    def real(self):
        return F(self.spec.norm(self.row),self.denominator)

    @property
    def limit(self):
        return self.real*(1+F(self.spec.tolerance))

    @cached_property
    def coords(self):
        return self.spec.coordinates(self.row,self.denominator)


def exchange(spec):
    scale=factorial(spec.sites[-1])
    nodes=[i*spec.n//spec.k for i in range(spec.k+1)]
    path=[]
    while True:
        x,m=cardinal(spec,nodes,scale)
        norm=spec.norm(x)
        check(not path or path[-1][1]>norm,"nondecreasing exchange")
        path.append((tuple(nodes),norm))
        d=[(1 if a>0 else -1 if a<0 else 0)*w*scale for a,w in zip(x,spec.weights)]
        moves=[]
        step=0
        for i in range(spec.n+1):
            if i in nodes:
                continue
            v=motion(spec,nodes,m,i,scale)
            moves.append((i,v))
            d[i]=-sum(d[j]*v[j] for j in nodes)//scale
            excess=abs(d[i])-spec.weights[i]*scale
            if excess>step:
                step=excess
                enter=i
                sign=1 if d[i]>0 else -1
                leave=min((F(-x[j],sign*v[j]),j) for j in nodes if sign*x[j]*v[j]<0)[1]
        if step<=0:
            return Optimum(spec,tuple(nodes),scale,x,tuple(d),tuple(path),tuple(moves))
        nodes.remove(leave)
        nodes.append(enter)
        nodes.sort()


def interval(row,direction,weights,cap):
    """Extrema of sum w |row + t direction| <= cap. Units match row."""
    terms=sorted((F(-a,b),w*abs(b)) for a,b,w in zip(row,direction,weights,strict=True) if b)
    constant=sum(w*abs(a) for a,b,w in zip(row,direction,weights) if not b)
    slope=-sum(w for _,w in terms)
    intercept=constant+sum(v*w for v,w in terms)
    lo=(cap-intercept)/slope
    hi=None
    for turn,w in terms:
        slope+=2*w
        intercept-=2*w*turn
        if slope<0:
            lo=max(lo,(cap-intercept)/slope)
        elif slope>0:
            candidate=(cap-intercept)/slope
            hi=candidate if hi is None else min(hi,candidate)
        else:
            check(intercept<=cap,"line outside limit")
    check(lo<=hi,"empty line")
    return lo,hi


def rays(opt):
    """Compute exactly two signals per inactive site. No support enumeration."""
    spec=opt.spec
    budget=opt.limit*opt.denominator
    out=[]
    for i,d in opt.directions:
        lo,hi=interval(opt.row,d,spec.weights,budget)
        check(lo<0<hi,"optimum is not interior to the budget")
        vector=spec.coordinates(d,0)
        check(spec.construct(vector,0)==d,"chart inverse")
        out.append((i,lo,hi,vector))
    return tuple(out)
