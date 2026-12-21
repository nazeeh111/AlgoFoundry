"""Fit a shared priority function through every reachable order of each signal.

A batch packs graphs using increasing remaining dimension. Forward
values are exact policy expectations over the terminal costs (to float
precision). Reverse adjoints carry the total probability of arriving
at a state, summing over every predecessor, including repeated edges.
"""
from dataclasses import dataclass
from pathlib import Path
from math import log1p
import numpy as np

from .rounding import FEATURES,BASE,COUPLING
from .scan import check
from .scan_search import read

D=len(FEATURES)
H=12
SHAPES=dict(direct=(D,),matrix=(D,H),bias=(H,),out=(H,))


def encode(parameters):
    return {k:v.tolist() for k,v in parameters.items()}


def decode(data):
    check(set(data)==set(SHAPES),"parameters")
    values={k:np.asarray(v,dtype=np.float64) for k,v in data.items()}
    check(all(v.shape==SHAPES[k] and np.isfinite(v).all() for k,v in values.items()),
          "invalid parameters")
    return values


def start(seed,linear=False):
    rng=np.random.default_rng(seed)
    z=0. if linear else 1.
    return dict(direct=np.zeros(D),matrix=rng.normal(0,.15,(D,H))*z,
                bias=np.zeros(H),out=rng.normal(0,.08,H)*z)


def scores(w,x):
    hidden=np.tanh(x@w["matrix"]+w["bias"])
    return x@w["direct"]+hidden@w["out"],hidden


def backward(w,x,h,g):
    d=g[:,None]*w["out"]*(1-h*h)
    return dict(direct=x.T@g,matrix=x.T@d,bias=d.sum(axis=0),out=h.T@g)


class Actor:
    def __init__(self,w):
        self.w=decode(w)

    @classmethod
    def load(cls,path=Path("model/round.json")):
        r=read(path)
        check(r["features"]==list(FEATURES),"wrong priority inputs")
        return cls(r["weights"])

    def __call__(self,features):
        v,_=scores(self.w,np.asarray(features,dtype=np.float64))
        check(np.all(np.isfinite(v)),"invalid priority")
        return int(np.argmax(np.rint(v*1.e6)))


def utility(graph,cost,loss):
    cap=graph.gain*graph.limit
    reference=graph.gain*graph.real
    check(cost>=reference,"better than the real minimum")
    factor=float((cost-reference)/(cap-reference))
    failure=float(cost>cap)
    if loss=="fail":
        return failure
    if loss=="excess":
        return min(3.,log1p(factor))
    if loss=="mix":
        return failure+min(2.,log1p(factor))*.5
    raise ValueError("unknown terminal cost")


@dataclass
class Layer:
    nodes:slice
    arcs:slice
    children:np.ndarray


class Batch:
    def __init__(self,graphs,loss="mix",scramble=None,inputs="all"):
        # Leaves first, then states with 2, 3, ... free coordinates.
        self.cases=len(graphs)
        check(self.cases and all(g.root>=0 for g in graphs),"no choice")
        values=[]
        labels=[]
        for g in graphs:
            label={}
            for i,cost in enumerate(g.terminals):
                label[-i-1]=len(values)
                values.append(utility(g,cost,loss))
            labels.append(label)
        rng=np.random.default_rng(scramble) if scramble is not None else None
        x=[]
        self.layers=[]
        count=len(values)
        for size in range(2,1+max(g.spec.size for g in graphs)):
            kids=[]
            stop=count
            first=len(x)
            for g,t in zip(graphs,labels):
                for code,row,nexts in g.levels.get(size,()):
                    targets=[t[child] for child in nexts]
                    if rng is not None:
                        rng.shuffle(targets)
                    kids.append(targets)
                    x.extend(row)
                    t[code]=stop
                    stop+=1
            if kids:
                layer=Layer(slice(count,stop),slice(first,len(x)),np.array(kids,dtype=np.int32))
                check(layer.children.max()<count and layer.children.size==len(x)-first,"invalid graph")
                self.layers.append(layer)
                count=stop
        self.nodes=count
        self.x=np.array(x,dtype=np.float64)
        self.term=np.array(values,dtype=np.float64)
        self.roots=np.array([t[g.root] for g,t in zip(graphs,labels)],dtype=np.int32)
        if inputs=="unary":
            self.x[:,len(BASE):]=0
        elif inputs=="coupling":
            self.x[:,len(BASE)+len(COUPLING):]=0
        elif inputs=="blind":
            self.x[:,7:10]=0
        else:
            check(inputs=="all","unknown feature control")

    def objective(self,w,gradient=True):
        a,h=scores(w,self.x)
        v=np.empty(self.nodes)
        v[:len(self.term)]=self.term
        probabilities=[]
        for layer in self.layers:
            r=a[layer.arcs].reshape(layer.children.shape)
            p=np.exp(r-r.max(axis=1,keepdims=True))
            p/=p.sum(axis=1,keepdims=True)
            v[layer.nodes]=(p*v[layer.children]).sum(axis=1)
            probabilities.append(p)
        if not gradient:
            return float(v[self.roots].mean())
        d=np.zeros_like(a)
        visit=np.zeros_like(v)
        visit[self.roots]=1./self.cases
        for layer,p in zip(reversed(self.layers),reversed(probabilities)):
            weight=visit[layer.nodes,None]*p
            np.add.at(visit,layer.children,weight)
            advantage=v[layer.children]-v[layer.nodes,None]
            d[layer.arcs]=(weight*advantage).ravel()
        check(abs(visit[:len(self.term)].sum()-1.)<1.e-9,"lost order mass")
        return float(v[self.roots].mean()),backward(w,self.x,h,d)
