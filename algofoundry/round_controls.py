"""Analytic, retrieval and failed-intervention controls for one-pass rounding."""
from fractions import Fraction as F
from math import log1p
import numpy as np

from .scan import check
from .rounding import FEATURES,Frame,generate


def direct(opt,gain,which):
    """The weighted quadratic pilot. Use the actual inverse map, avoiding a solve."""
    spec=opt.spec
    s=spec.size
    D=opt.denominator
    center=[F(a*gain,D) for a in opt.coords]
    point=[round(x) for x in center]
    order=list(range(s))
    if which!="nearest":
        check(which in DIRECT,
              "unknown direct rule")
        # At zero position i, a unit change in that reading moves the
        # coordinates along column i of T. T is the inverse of H.
        T=[]
        target=[]
        delta=gain*(opt.limit-opt.real)/s
        for i,v in opt.directions:
            w=spec.weights[i]
            d=F(0) if which=="no-dual" else F(opt.dual[i],w*D)
            weighting=d if which!="plain-weight" else F(0)
            shift=d if which!="no-shift" else F(0)
            weight=w*max(F(1,20),1-abs(weighting))
            T.append([float(F(q,D)/weight) for q in spec.coordinates(v,0)])
            target.append(float(shift*delta))
        scaled=np.array(T,dtype=np.float64).T
        covariance=scaled@scaled.T
        update=scaled@np.array(target)
        bias=np.array([float(a-b) for a,b in zip(center,point)])+update
        unused=set(range(s))
        order=[]
        for _ in range(s):
            if which=="quadratic-first":
                j=min(unused)
            elif which=="quadratic-exposed":
                j=min(unused,key=lambda i:(-round((round(bias[i])-bias[i])**2/
                                                    covariance[i,i],9),i))
            else:
                j=min(unused,key=lambda i:(round(log1p(covariance[i,i]),12),i))
            check(covariance[j,j]>0,"quadratic covariance lost rank")
            order.append(j)
            unused.remove(j)
            v=covariance[:,j].copy()
            increment=round(float(bias[j]))
            point[j]+=increment
            step=(increment-bias[j])/v[j]
            covariance-=np.outer(v,v)/v[j]
            bias+=v*step*(.8 if which=="damped" else 1.)
    x=spec.construct(point,gain)
    value=spec.test(x,gain)
    return dict(order=tuple(order),coords=tuple(point),x=x,cost=value,success=value<=gain*opt.limit)


def conditional_targets(graph):
    """Average terminal cost of each action with a uniform random continuation."""
    start=graph.gain*graph.real
    width=graph.gain*(graph.limit-graph.real)
    costs={-i-1:int(v>start+width)+.5*min(2.,log1p(float((v-start)/width)))
           for i,v in enumerate(graph.terminals)}
    for size,group in sorted(graph.levels.items()):
        for code,row,child in group:
            values=[costs[x] for x in child]
            expected=sum(values)/size
            costs[code]=expected
            for descriptors,u in zip(row,values):
                yield descriptors,u-expected


class Memory:
    """Five-nearest empirical mean excess with deterministic tie handling."""
    def __init__(self,groups):
        rows=[record for stage in groups for group in stage for graph in group
              for record in conditional_targets(graph)]
        self.keys=np.array([u for u,_ in rows],dtype=np.float64)
        self.regret=np.array([y for _,y in rows],dtype=np.float64)
        self.norm=(self.keys**2).sum(axis=1)
        check(len(self.keys)>=5 and self.keys.shape[1]==len(FEATURES),"missing memory")
        self.reset()

    def reset(self):
        self.matches=0
        self.distances=0

    def __call__(self,rows):
        x=np.array(rows,dtype=np.float64)
        distances=(x*x).sum(axis=1,keepdims=True)+self.norm-2*x@self.keys.T
        self.distances+=distances.size
        self.matches+=int((distances.min(axis=1)<1.e-12).sum())
        quantized=np.rint(distances*1.e7)
        result=[]
        for q in quantized:
            threshold=np.partition(q,4)[4]
            take=np.flatnonzero(q<threshold)
            tied=np.flatnonzero(q==threshold)[:5-len(take)]
            result.append(self.regret[take].sum()+self.regret[tied].sum())
        return int(np.argmin(np.rint(1.e7*np.array(result))))


DIRECT=("nearest","quadratic","quadratic-first","quadratic-exposed","damped",
        "no-dual","no-shift","plain-weight")


def raw_chart(opt,base,gain,policy):
    """Ordinary monomial coefficients of Q, skipping the missing pivot.

    Transform the same collection of real signals. Integer coordinates
    can be mapped in either direction because both bases are unimodular.
    """
    spec=opt.spec
    missing=spec.family=="missing"
    free=[i for i in range(spec.size+int(missing)) if not missing or i!=spec.lag]
    A=[[q[i] for q in spec.quotient] for i in free]
    mu=tuple(sum(a*b for a,b in zip(row,base.mean)) for row in A)
    v=[[sum(a*b for a,b in zip(row,col)) for col in base.cov] for row in A]
    K=tuple(tuple(sum(a*b for a,b in zip(u,r)) for r in A) for u in v)
    f=Frame(mu,K,base.den,base.scale,1,base.labels)
    raw,order=generate(f.at_gain(gain),policy)
    quotient=[0]*(spec.size+int(missing))
    for i,z in zip(free,raw):
        quotient[i]=z
    row=[0]*(spec.n+1+int(missing))
    for i,a in enumerate(quotient):
        for j,b in enumerate(spec.difference):
            row[i+j]+=a*b
    if missing:
        correction=row[spec.lag]
        for j,b in enumerate(spec.difference):
            row[spec.lag+j]-=b*correction
        check(row.pop(spec.lag)==0,"missing pivot")
    coords=spec.coordinates(row,0)
    check(all(sum(a*b for a,b in zip(r,coords))==v for r,v in zip(A,raw)),"raw chart conversion")
    x=spec.construct(coords,gain)
    cost=spec.test(x,gain)
    return dict(order=order,raw=raw,coords=coords,x=x,cost=cost,success=cost<=gain*opt.limit)
