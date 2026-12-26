from os import environ
from pathlib import Path
from time import process_time as clock
from collections import Counter
from itertools import product
import numpy as np
import json
from bench.marginal_development import linear
p=Path(environ["AF_PILOT_OUT"])
tags=['derivative','block','forecast','change','missing','cycle','surface']
class Dev:
 def __init__(self):
    items=[]
    for f in sorted((p/'signed').glob('*.npz')):
        with np.load(f,allow_pickle=False) as data:
            tag=tags.index(str(data['tag']))
            items.append((data['q'],tag,data['h'],data['labels'],data['costs'],f.stem,data['valid']))
            self.names=data["names"].tolist()
    assert len(items)==642 and len({q[5] for q in items})==642
    self.tags=np.array([q[1] for q in items])
    self.keys=[q[5] for q in items]
    start=np.cumsum([0]+[len(q[0]) for q in items])
    self.start=start[:-1]
    self.seq=items
    self.num=np.diff(start)
    self.size=np.array([(int(a)+1).bit_length() for a in self.num])
    self.row=np.repeat(np.arange(len(items)),self.num)
    self.who=self.tags[self.row]
    self.q=np.concatenate([q[0] for q in items])
    self.h=np.concatenate([q[2] for q in items])
    self.y=np.concatenate([q[3] for q in items])
    self.good=np.zeros((len(items),max(self.num)+1),bool)
    self.cost=np.zeros(self.good.shape)
    self.valid=[]
    for j,(_,_,_,_,c,_,ok) in enumerate(items):
        self.good[j,:len(ok)]=ok
        self.cost[j,:len(c)]=c
        self.valid.append(ok.any())
    self.solvable=np.asarray(self.valid)
    self.fit=self.who<=4
    self.test=self.tags>4
    self.rng=np.random.default_rng(876)
 def evaluate(self,x,sample=None,return_index=False):
    if x.ndim==1:x=x[:,None]
    idx=np.arange(len(self.tags)) if sample is None else np.flatnonzero(sample)
    loc=np.zeros((len(idx),x.shape[1]),int)
    size=self.num[idx,None]
    for j in range(7):
        a=loc<size
        u=np.minimum(loc,size-1)+self.start[idx,None]
        action=x[u,np.arange(x.shape[1])[None,:]]>1e-7
        loc=np.where(a,2*loc+1+action,loc)
    if return_index:return loc-size
    return self.good[idx[:,None],loc-size]
 def report(self,x):
    hits=self.evaluate(x)
    return [int(hits[self.tags==i].sum()) for i in range(7)]
 def accuracy(self,values):
    hits=self.evaluate(values)
    return np.stack([hits[self.tags==i].sum(axis=0) for i in range(7)],axis=0)
 def fields(self,form,columns):
    a,b=self.q[:,0,columns],self.q[:,1,columns]
    if form=='raw':return a-b
    if form=='log':return np.log1p(a)-np.log1p(b)
    if form=='rel':return (a-b)/(.5+a+b)
    if form=='signed':return (a-b)/(1+abs(a-b))
    if form=='unit':return (a-b)/(1e-9+a+b)
    raise ValueError(form)
 def cuts(self):
    return dict(legacy=slice(0,30),signed=slice(30,None),all=slice(None),cheap=[0,1,23,24,25,26,27,28,29,32,33,36,37,40,41],axis=[0,1,32,33,36,37,40,41],uniform=[0,1,50,53,54,57,58],direct=[0,1,23,24,25,26,27,28,29])

def test():
 t=clock()
 data=Dev()
 delta=data.q[:,0]-data.q[:,1]
 a=data.accuracy(delta)
 print("loaded",len(data.row),clock()-t,flush=True)
 print("oracle",[int(data.good[data.tags==i].any(axis=1).sum()) for i in range(7)])
 for i,tag in enumerate(tags):
    order=np.argsort(-a[i])
    print(tag,[(data.names[j],int(a[i,j])) for j in order[:8]],flush=True)
 for x in [0,1,2]:
    set1=data.who<=([0,2,4][x])
    samples=np.flatnonzero(set1 & (abs(data.y)>1.e-14))
    X=data.fields('raw',slice(0,30))
    print('previous',x,data.report(X@linear(X[samples],data.y[samples],.01)),flush=True)
 output={}
 for form in ['raw','log','rel','signed','unit']:
    for key,sl in data.cuts().items():
        X=data.fields(form,sl)
        rows=[]
        for penalty in [.01,.1,1.,10.]:
            w=linear(X[samples],data.y[samples],penalty)
            rows.append(data.report(X@w))
        output[form+'-'+key]=rows
        print(form,key,[(sum(r[:5]),*r[-2:]) for r in rows],round(clock()-t,2),flush=True)
 with (p/'basic-choices.json').open('x') as f:json.dump(dict(fitted=output,fixed=dict(zip(data.names,a.T.tolist()))),f)
if __name__=='__main__':test()
