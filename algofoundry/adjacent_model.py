"""Learn how early rounding changes affect the remaining phases."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import log1p
from pathlib import Path
import numpy as np
from .adjacent import INPUTS
from .scan import check
from .scan_search import read

D=len(INPUTS)
H=12
SHAPE=dict(direct=(D,),matrix=(D,H),bias=(H,),out=(H,))


def initialize(seed,linear=False):
    rng=np.random.default_rng(seed)
    scale=0. if linear else .25
    return dict(direct=np.zeros(D),matrix=rng.normal(0,scale,(D,H)),
                bias=np.zeros(H),out=rng.normal(0,scale,H))


def encode(w):
    return {k:v.tolist() for k,v in w.items()}


def decode(raw):
    w={k:np.asarray(a,dtype=np.float64) for k,a in raw.items()}
    check(w.keys()==SHAPE.keys() and all(w[k].shape==s and np.isfinite(w[k]).all()
                                          for k,s in SHAPE.items()),"bad parameters")
    return w


def evaluate(w,x):
    h=np.tanh(x@w["matrix"]+w["bias"])
    return x@w["direct"]+h@w["out"],h


def backward(w,x,h,g):
    z=(g[:,None]*w["out"])*(1-h*h)
    return dict(direct=x.T@g,matrix=x.T@z,bias=z.sum(axis=0),out=h.T@g)


class Policy:
    def __init__(self,w):
        self.w=decode(w)

    @classmethod
    def load(cls,path=Path("model/adjacent.json")):
        data=read(path)
        check(data["features"]==list(INPUTS),"wrong observation")
        return cls(data["weights"])

    def logit(self,rows):
        x=np.asarray(rows,dtype=np.float64)
        z,_=evaluate(self.w,x.reshape(-1,D))
        near,other=z.reshape(2,-1).sum(axis=1)
        return round(float(other-near),6)

    def __call__(self,rows):
        return int(self.logit(rows)>0)


def losses(meta,kind):
    base=F(meta["real"])*(1<<meta["bits"])
    slack=F(meta["limit"])*(1<<meta["bits"])-base
    result=[]
    for cost in meta["costs"]:
        check(cost>=base,"infeasible reference")
        x=float((cost-base)/slack)
        a=float(cost>base+slack)
        b=log1p(min(x,10.))
        result.append(a if kind=="forced" else b if kind=="excess" else a+.25*b)
    return np.asarray(result)


def targets(costs,near=.8):
    """Optimal child loss difference, weighted by fixed prefix occupancy."""
    size=len(costs).bit_length()-1
    check(len(costs)==1<<size and size>=1,"requires a full tree")
    labels=[]
    for depth in reversed(range(size)):
        pair=costs.reshape(-1,2)
        count=np.array([n.bit_count() for n in range(1<<depth)])
        prob=near**(depth-count)*(1.-near)**count
        # Positive means that moving to the other integer is preferable.
        labels.append((pair[:,0]-pair[:,1])*prob)
        costs=pair.min(axis=1)
    return np.concatenate(labels[::-1])


@dataclass
class Batch:
    x:object
    starts:object
    owner:object
    label:object
    cases:int

    @classmethod
    def make(cls,records,kind="learn",rng=None):
        arrays=[]
        sizes=[]
        y=[]
        for meta,layers in records:
            for layer in layers:
                v=np.asarray(layer,dtype=float)
                check(v.ndim==4 and v.shape[1]==2 and v.shape[-1]==D,"feature layout")
                arrays.append(v.reshape(-1,D))
                sizes.extend([v.shape[2]]*(2*len(v)))
            v=targets(losses(meta,kind),.5 if kind=="uniform" else .8)
            y.extend(v)
        x=np.concatenate(arrays)
        if kind=="own":
            x[x[:,0]==0,:]=0
        elif kind=="phase":
            x[:,2:7]=0
        elif kind=="scale":
            x[:,[1,4,6,7]]=0
        starts=np.cumsum([0]+sizes[:-1])
        owner=np.repeat(np.arange(len(sizes)),sizes)
        label=np.asarray(y)
        check(len(label)*2==len(starts) and len(owner)==len(x),"wrong segment layout")
        if kind=="broken":
            label*=rng.choice([-1,1],size=len(y))
        return cls(x,starts,owner,label,len(records))

    def logits(self,w):
        z,h=evaluate(w,self.x)
        scores=np.add.reduceat(z,self.starts).reshape(-1,2)
        return scores[:,1]-scores[:,0],h

    def loss(self,w,grad=True):
        y=self.label
        z,h=self.logits(w)
        value=np.abs(y)@np.logaddexp(0,-np.sign(y)*z)/self.cases
        if not grad:
            return float(value)
        prob=1/(1+np.exp(-np.clip(z,-500,500)))
        signal=(prob-(y>0))*np.abs(y)/self.cases
        partial=np.column_stack((-signal,signal)).ravel()[self.owner]
        return float(value),backward(w,self.x,h,partial)


def train(w,batches,order,rate=.025):
    first={k:np.zeros_like(v) for k,v in w.items()}
    second={k:np.zeros_like(v) for k,v in w.items()}
    for n,j in enumerate(order,1):
        batch=batches[j]
        loss,g=batch.loss(w)
        check(np.isfinite(loss),"diverged")
        for k,v in w.items():
            first[k]=.9*first[k]+.1*g[k]
            second[k]=.999*second[k]+.001*g[k]**2
            v-=rate*(first[k]/(1-.9**n))/(np.sqrt(second[k]/(1-.999**n))+1.e-8)
        yield j,round(loss,10),len(batch.x),len(batch.label)
