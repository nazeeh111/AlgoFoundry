"""Exploratory development using fully exposed trees. Score by exact leaves."""
from pathlib import Path
from time import process_time
import numpy as np
import sys
import itertools
from collections import Counter
from json import load

paths=Path('work/next')
def gather(domain):
    x=[]
    names=[]
    h=[]
    starts=[]
    n=0
    tags=[]
    true=[]
    best=[]
    remain=[]
    is_success=[]
    for s in domain:
        folder=paths/s
        files=sorted(folder.glob("*.npz"))
        for name in files:
            with np.load(name,allow_pickle=False) as f:
                tags.append(str(f["tag"]))
                names.append(str(f["key"]))
                h.append(int(f["h"]))
                a=f["features"]
                c=f["costs"]
                bits=f["ok"]
            assert a.shape[-1]==48 and len(a)==2*((1<<h[-1])-1)
            u,q=len(a),h[-1]
            # Index 0,1 dummies. Store descendant minimum for every partial move.
            x.append(a)
            starts.append(n-2)
            n+=u
            val=[c]
            chosen=[bits]
            rem=[np.zeros_like(c,dtype=np.int64)]
            for j in range(1,q):
                val.append(val[-1].reshape(-1,2).min(1))
                chosen.append(chosen[-1].reshape(-1,2).any(1))
                rem.append(np.full_like(val[-1],j,dtype=np.int64))
            true.append(np.concatenate(val[::-1]))
            is_success.append(np.concatenate(chosen[::-1]))
            best.append(float(c.min()))
            remain.append(np.concatenate(rem[::-1]))
        print(s,"tasks",len(files),flush=True)
    return np.asarray(tags),names,np.asarray(starts),np.asarray(h),np.concatenate(x),np.concatenate(remain),np.concatenate(true),np.concatenate(is_success)

class Table:
    def __init__(self,domain):
        self.tags,self.names,self.starts,self.h,self.x,self.left,self.target,self.ok=gather(domain)
        self.squash=lambda u: 1.-1./(1.+np.maximum(u,0))
        self.subsets=[]
        self.rows=np.arange(len(self.h))
        for j in range(self.h.max()):
            idx=np.where(self.h>j)[0]
            self.subsets.append((idx,(self.h==j+1)[idx]))
        self.possible=self.ok[self.starts+2]|self.ok[self.starts+3]
        self.y=self.squash(self.target)
        print("costs",self.x.shape,"depth",np.bincount(self.h),"ceiling",self.possible.sum(),flush=True)
    def beam(self,score,log=None,width=2):
        paths=np.ones((len(self.h),width),np.int32)
        table=np.empty_like(paths)
        for j,(idx,final) in enumerate(self.subsets):
            k=min(1<<j,width)
            choices=(paths[idx,:k,None]*2+np.arange(2)).reshape(len(idx),-1)
            codes=self.starts[idx,None]+choices
            if log is not None and j:log.append((j,idx,codes,final))
            ranks=np.lexsort((choices,score[codes]),axis=1)[:,:width]
            new=np.take_along_axis(choices,ranks,axis=1)
            paths[idx,:min(width,2*k)]=new
        return self.starts[:,None]+paths
    def results(self,score):
        ids=self.beam(score)
        hit=self.ok[ids]
        return np.stack([hit[:,0],hit.any(axis=1)],axis=1).astype(int)
    def features(self,kind):
        x=self.x
        if kind=='s':return self.squash(x)
        if kind=='l':return np.log1p(x.clip(min=0,max=1000.))
        if kind=='p':return np.sqrt(x.clip(min=0,max=5.))
        if kind=='r':return x.clip(min=0,max=4.)
        if kind=='a':return np.column_stack([self.features(k) for k in 'slp'])
        raise KeyError(kind)
    def pairs(self,log,choice):
        examples=[]
        for j,rows,block,last in log:
            i,z=np.triu_indices(block.shape[1],1)
            u,v=block[:,i].ravel(),block[:,z].ravel()
            indices=np.repeat(rows,len(i))
            y=self.y
            if choice=='risk':gap=y[u]-y[v]
            elif choice=='pass':gap=self.ok[v].astype(float)-self.ok[u]
            elif choice=='mixed':gap=y[u]-y[v]+self.ok[v]-self.ok[u]
            else:raise KeyError(choice)
            mask=(np.abs(gap)>0)
            examples.extend([(u[mask],v[mask],indices[mask],gap[mask])])
        return tuple(np.concatenate(a) for a in zip(*examples))

def logistic(x,y,weight,reg):
    v=np.zeros(x.shape[-1])
    for _ in range(12):
        p=1/(1+np.exp(np.clip(-(x@v),-32,32)))
        delta=np.linalg.solve((x.T*(weight*p*(1-p)))@x+reg*np.eye(len(v)),x.T@(weight*(y-p))-v*reg)
        v+=delta
        if abs(delta).max()<1.e-7:break
    return v

def baseline(t):
    tags=np.unique(t.tags)
    print("controls",tags,flush=True)
    print("reachable",[(k,sum((t.tags==k)&t.possible))for k in tags],flush=True)
    print("best",t.results(t.target).sum(0),flush=True)
    d=t.x
    for i in range(18):
        score=d[:,i]
        value=t.results(score)
        print(i,value.sum(0),[value[t.tags==k].sum() for k in tags],flush=True)
    # Directly probe the difference between mis-pruning and mis-ranking.
    calls=[]
    ids=t.beam(d[:,9],calls)
    moves={}
    for j,rows,block,last in calls:
        selected=block[np.arange(len(block))[:,None],np.lexsort((block,d[:,9][block]),axis=1)[:,:2]]
        lost=t.ok[block].any(axis=1)&~t.ok[selected].any(axis=1)
        for i in rows[lost]:
            moves.setdefault(t.tags[i],Counter())[t.h[i]-1-j]+=1
    print("last surviving prefix was lost with this many decisions left",moves,flush=True)

def fit(t):
    n=len(t.h)
    kinds=[("early",~np.isin(t.tags,["cycle","surface","heat","aperture"])),
           ("history",~np.isin(t.tags,["heat","aperture"])),
           ("all",np.full(n,True))]
    base=t.x[:,9]
    log=[]
    t.beam(base,log)
    for group,condition in kinds:
        table={}
        for k,method in itertools.product(['s','p','l','r'],['pass','risk','mixed']):
            X=t.features(k)
            for lam in (.01,.1,1,10):
                u,v,rows,gap=t.pairs(log,method)
                ok=condition[rows]
                x=X[u[ok]]-X[v[ok]]
                w=logistic(x,(gap[ok]>0).astype(float),abs(gap[ok]),lam)
                pred=X@w
                for alpha in (0.,.1,.3,1.,3.,12.):
                    scores=t.results(np.round(pred+alpha*X[:,9],8))
                    result=[int(scores[mask].sum()) for _,mask in kinds]
                    result.extend(int(scores[t.tags==tag].sum()) for tag in ('cycle','surface','heat','aperture'))
                    table[(k,method,lam,alpha)]=result
        part=[name for name,_ in kinds].index(group)
        print(group,'best train',sorted(table.items(),key=lambda r:-r[1][part])[:5],flush=True)
        print(group,'best full',sorted(table.items(),key=lambda r:-r[1][2])[:4],flush=True)
        print(group,'best future',sorted(table.items(),key=lambda r:-sum(r[1][5:]))[:3],flush=True)

if __name__=='__main__':
    start=process_time()
    t=Table(sys.argv[1:] or ['earlier'])
    baseline(t);fit(t)
    print('CPU',process_time()-start,flush=True)
