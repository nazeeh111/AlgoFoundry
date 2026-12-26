from dev import *
from occupancy import Wins
def extend(x,d,kind,form="raw",gate="all",mix=1.):
    names=x.shape[-1]
    a,b=x[:,0],x[:,1]
    n=d.h>1
    if gate!='all':n=n&(d.h==int(gate))
    idx=np.flatnonzero(n)
    left=2*idx-d.start[d.row[idx]]+1
    right=left+1
    if kind=='weak':
        A=x[left,0]
        B=x[right,0]
    if kind=='min':
        A=x[left].min(axis=1)
        B=x[right].min(axis=1)
    if kind=='sum':
        A=x[left].mean(axis=1)
        B=x[right].mean(axis=1)
    if kind=='max':
        A=x[left].max(axis=1)
        B=x[right].max(axis=1)
    if kind=='soft':
        A=np.logaddexp(-x[left,0]*4,-x[left,1]*4)/-4.
        B=np.logaddexp(-x[right,0]*4,-x[right,1]*4)/-4.
    raw=x.copy()
    raw[idx,0]=a[n]*(1-mix)+mix*A
    raw[idx,1]=b[n]*(1-mix)+mix*B
    av,bv=raw[:,0],raw[:,1]
    if form=='raw':return av-bv
    if form=='rel':return (av-bv)/(.5+av+bv)
    if form=='log':return np.log1p(av)-np.log1p(bv)
def run():
    d=Dev()
    j=Wins(d,~d.test)
    t=clock()
    samples=np.flatnonzero(d.fit&(abs(d.y)>1e-14))
    output={}
    for g in ('all','2','3','4','5'):
        for mode in ('min','weak','sum','max','soft'):
            z=extend(d.q,d,mode,gate=g)
            res=d.accuracy(z)
            srcs=res[:5].sum(0)
            dest=res[5:].sum(0)
            i=srcs.argmax()
            k=dest.argmax()
            fixed=dict(zip(d.names,res.T.tolist()))
            print(g,mode,'source',d.names[i],int(srcs[i]),int(dest[i]),'dev',d.names[k],int(srcs[k]),int(dest[k]),flush=True)
            output[f'{g}-{mode}']=fixed
        q=d.q[:,:,0:30]
        for form in ('rel','log'):
            X=d.fields(form,slice(0,30))
            new=[extend(q,d,m,form,g) for m in ('min','weak','sum')]
            for nm,xx in (('min',new[0]),('combined',np.column_stack([X,new[0]])),('three',np.column_stack([X,*new]))):
                results=[]
                for method in ('classic','uniform','log'):
                    if method=='classic':w=linear(xx[samples],d.y[samples],.1)
                    else:w=j.fit(xx,.1,method)[0]
                    result=d.report(xx@w)
                    output[f'{g}-{form}-{nm}-{method}']=result
                    results.append([sum(result[:5]),*result[-2:]])
                print(g,form,nm,results,round(clock()-t,2),flush=True)
    with (p/'extra-choices.json').open('x') as f:json.dump(output,f)
if __name__=='__main__':run()
