"""Learn a conditional distribution of unresolved sensor contributions.

For a symmetric signed increment of magnitude t, the expected absolute
value at x is |x| + max(0,t-|x|). A mixture learns both the probability
and the three coefficients of each t. Only training uses complete trees.
"""
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from .adjacent_model import targets,losses
from .scan import check
from .scan_search import read

ATOMS=8
INPUTS=("absolute","excess","uniform","phase","next")
SHAPE=dict(program=(3,ATOMS),mass=(ATOMS,))
SHARPNESS=16.


def encode(w):
    return {k:u.tolist() for k,u in w.items()}


def decode(raw):
    w={k:np.asarray(x,dtype=np.float64) for k,x in raw.items()}
    check(w.keys()==SHAPE.keys() and all(w[k].shape==sh and np.isfinite(w[k]).all()
          for k,sh in SHAPE.items()),"distribution weights")
    return w


def initialize(seed):
    rng=np.random.default_rng(seed)
    return dict(program=rng.normal(-1.,1.5,SHAPE["program"]),mass=rng.normal(0,.5,ATOMS))


def effective(w):
    p=np.exp(w["mass"]-w["mass"].max())
    return np.logaddexp(0,w["program"]),p/p.sum()


def value(inputs,program,mass):
    # Last two dimensions are reading and feature.
    x=np.asarray(inputs,dtype=np.float64)
    t=np.maximum(0.,x[...,2:]@program-x[...,0:1])
    return (x[...,1]+t@mass).sum(axis=-1)


class Rule:
    def __init__(self,w):
        self.program,self.mass=effective(decode(w))

    @classmethod
    def load(cls,path=Path("model/marginal.json")):
        record=read(path)
        check(record["features"]==list(INPUTS),"wrong sensor inputs")
        return cls(record["weights"])

    def __call__(self,x):
        a,b=value(x,self.program,self.mass)
        return int(round(float(a-b),6)>0)


@dataclass
class Batch:
    x:object
    raw:object
    start:object
    parent:object
    labels:object
    size:int

    @classmethod
    def build(cls,items,kind="learn",seed=0):
        values=[]
        labels=[]
        widths=[]
        for meta,rows in items:
            n,c,m,f=rows.shape
            check(c==2 and f==5 and len(meta["costs"])==n+1,"physical tree size")
            widths.extend([m]*(2*n))
            values.append(rows.reshape(-1,5))
            target=targets(losses(meta,kind),.5 if kind=="uniform" else .8)
            labels.append(target)
        x=np.concatenate(values)
        check(np.isfinite(x).all() and x.min()>=0,"invalid scale")
        y=np.concatenate(labels)
        if kind=="broken":
            y*=np.random.default_rng(seed).choice([-1,1],len(y))
        if kind=="no_next":
            x[:,4]=0.
        if kind=="no_phase":
            x[:,3:]=0.
        starts=np.cumsum([0]+widths[:-1])
        parent=np.repeat(np.arange(len(widths)),widths)
        base=np.add.reduceat(x[:,1],starts)
        return cls(x,base,starts,parent,y,len(items))

    def objective(self,w,grad=True):
        A,p=effective(w)
        activations=np.maximum(0.,self.x[:,2:]@A-self.x[:,0:1])
        cost=self.raw+np.add.reduceat(activations@p,self.start)
        levels=SHARPNESS*np.log1p(cost).reshape(-1,2)
        logits=levels[:,0]-levels[:,1]
        y=self.labels
        val=np.abs(y)@np.logaddexp(0.,-np.sign(y)*logits)/self.size
        if not grad:
            return float(val)
        prob=1/(1+np.exp(-np.clip(logits,-500,500)))
        delta=(prob-(y>0))*np.abs(y)/self.size
        sensitivity=SHARPNESS*np.stack([delta,-delta],axis=1).ravel()/(1+cost)
        excitation=sensitivity[self.parent]
        gradp=activations.T@excitation
        gradA=self.x[:,2:].T@((activations>0)*(excitation[:,None]*p))
        gradW=gradA/(1+np.exp(-np.clip(w["program"],-500,500)))
        return float(val),dict(program=gradW,mass=(gradp-gradp@p)*p)


def train(w,blocks,order,rate=.04):
    first={k:np.zeros_like(v) for k,v in w.items()}
    second={k:np.zeros_like(v) for k,v in w.items()}
    for n,j in enumerate(order,1):
        block=blocks[j]
        loss,g=block.objective(w)
        check(np.isfinite(loss),"invalid loss")
        for k,v in w.items():
            first[k]=.9*first[k]+.1*g[k]
            second[k]=.999*second[k]+.001*g[k]**2
            v-=rate*(first[k]/(1-.9**n))/(np.sqrt(second[k]/(1-.999**n))+1.e-8)
        yield j,round(loss,11),len(block.x),len(block.labels)
