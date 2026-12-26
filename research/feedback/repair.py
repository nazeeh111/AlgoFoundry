from dev import *
from fractions import Fraction as F
from pathlib import Path
class Store:
    def __init__(self,d):
        self.cases=[]
        for key in d.keys:
            with np.load(p/'last'/(key+'.npz'),allow_pickle=False) as raw:
                self.cases.append(tuple(raw[z] for z in ('terminal','gamma','b','jumps','initial')))
def transforms(score):
    level=len(score).bit_length()
    bit=np.arange(1<<level)[:,None]>>(np.arange(level)[::-1])&1
    n=np.zeros((len(bit),level),int)
    pos=np.zeros(len(bit),int)
    actions=np.empty_like(bit)
    for j in range(level):
        n[:,j]=pos
        a=bit[:,j]^(score[pos]>1e-7)
        actions[:,j]=a
        pos=2*pos+1+a
    return pos-len(score),n,actions
def build(d,store,base):
    if type(base)==str:
        score=d.fields('raw',[d.names.index(base)]).ravel()
    else:score=base
    rows=[]
    ready=[]
    for j in range(len(d.tags)):
        start=d.start[j]
        z=score[start:start+d.num[j]]
        nn,idx,v=transforms(z)
        m=idx.shape[1]
        ok=d.good[j,nn]
        bitsteps=(1<<np.arange(m)[::-1])
        gains=ok[np.arange(len(nn))[:,None]^bitsteps]
        cells=(~ok)&gains.any(axis=1)
        if ok[0] or not cells[0]:ready.append(int(ok[0]))
        else:ready.append(2)
        if d.test[j]:cells[1:]=False
        if not cells.any():continue
        masks=np.flatnonzero(cells)
        target=gains[cells]
        orig=nn[cells]
        hist=idx[cells]
        a=v[cells]
        y,g,B,jumps,initial=store.cases[j]
        sign=1-2*a
        gap=(z[hist]*sign)
        observed=y[orig]
        change=jumps[hist]*sign
        delta=B[None,:-1,:]*change[:,:,None]
        response=observed[:,None,:]
        pressure=np.sign(response)-g
        edge=abs(delta).sum(-1)
        slack=(abs(response)-g*response).sum(-1)
        forecast=(pressure*delta).sum(-1)
        floor=forecast+(abs(delta)*(response==0)).sum(-1)
        series=[]
        for alpha in (.125,.25,.5,.75):
            ss=(abs(response+alpha*delta)-abs(response)-alpha*delta*g).sum(-1)/alpha
            series.append(ss)
        total=(abs(delta)*np.maximum(0.,np.sign(response)*g)).sum(-1)
        active=np.sum(delta*delta,axis=-1)**.5
        features=d.q[start+hist]
        which=[0,1,20,23,24,26,28,29,33,37,41,65]
        fees=features[:,:,1,which]-features[:,:,0,which]
        norm=sign[:,:,None]*fees/(.01+features[:,:,0,which]+features[:,:,1,which])
        shift=abs(initial[hist])
        k=np.broadcast_to(np.arange(m,dtype=float),a.shape)
        initial_score=np.stack([k/7,(m-k)/7,1./(m-k),a,shift,
                        (1.-shift)*a+shift*(1-a),np.log1p(edge),np.log1p(active),
                        np.clip(gap,-5.,5.),gap/(1.+abs(gap))],axis=2)
        n=1.e-9
        A=np.stack([forecast,floor,*series,total,active],axis=2)
        activeP=(abs(response)-g*response)/(slack[:,:,None]+n)
        extra=np.stack([(pressure*delta*activeP).sum(-1),(.25*delta*g*(response==0)).sum(-1),
                        (abs(delta)*activeP).sum(-1)],axis=2)
        a1=np.concatenate([A,extra],axis=2)
        zz=np.concatenate((a1/(n+edge[:,:,None]),a1/(.2+abs(a1)),a1/(1.+abs(a1))*np.log1p(slack[:,:,None])),axis=2)
        allX=np.concatenate((initial_score,norm,zz),axis=2)
        for loc,q in enumerate(masks):
            rows.append((j,int(q),allX[loc],target[loc],m))
    return np.array(ready),rows
def compare(d,pack):
    ready,rows=pack
    training=[r for r in rows if not d.test[r[0]]]
    main=[r for r in rows if r[1]==0]
    x=np.zeros((len(main),7,main[0][2].shape[1]))
    valid=np.zeros(x.shape[:2],bool)
    y=np.zeros_like(valid)
    for i,(j,q,item,tgt,m) in enumerate(main):
        x[i,:m]=item
        valid[i,:m]=True
        y[i,:m]=tgt
    ids=np.array([r[0] for r in main])
    paths=[]
    meta=[]
    for j,q,item,target,m in training:
        if target.all():continue
        d1=item[target][:,None]-item[~target][None]
        paths.append(d1.reshape(-1,item.shape[1]))
        meta.extend([(j,q,m,d1.shape[0]*d1.shape[1])]*(d1.shape[0]*d1.shape[1]))
    X=np.concatenate(paths)
    col=np.arange(len(main))
    def judge(w):
        score=x@w
        choice=np.argmax(np.where(valid,score,-1.e100),axis=1)
        z=(ready==1)
        z[ids]=y[col,choice]
        return [int(z[d.tags==i].sum()) for i in range(7)]
    def report():
        return [[int(((ready==1)&ix).sum()),int(((ready>0)&ix).sum())] for ix in (~d.test,d.test)]
    info=np.asarray(meta)
    exposures=np.array([int(q).bit_count() for q in info[:,1]])
    results={}
    for group,selection in [('plain',np.arange(22)),('both',np.arange(X.shape[1])),('feedback',np.arange(22,X.shape[1]))]:
        for name,h in [('base',(exposures==0).astype(float)),('mix',np.exp(-1.5*exposures)),('near',np.exp(-3*exposures)),('all',np.ones(len(meta)))]:
            wt=h/info[:,3]
            wt=wt*80./wt.sum()
            z=X[:,selection]
            idx=wt>0
            for strength in (.1,1.,10.):
                w=np.zeros(X.shape[1])
                w[selection]=linear(z[idx],wt[idx],strength)
                results[f'{group}/{name}/{strength}']=judge(w)
    baselines={}
    for j in range(X.shape[1]):
        w=np.zeros(X.shape[1])
        w[j]=1.
        for b in (1.,-1.):baselines[str(int((j+1)*b))]=judge(w*b)
    return dict(size=len(training),n=len(paths),train_test=report(),trained=results,fixed=baselines)
def run():
    t=clock()
    d=Dev()
    store=Store(d)
    X=d.fields('raw',slice(0,30))
    ids=np.flatnonzero(d.fit&(abs(d.y)>1e-14))
    lin=X@linear(X[ids],d.y[ids],.01)
    out={}
    for name in ('first_threeq_phase','damp_threeq_first','damp_threeq_plain','first_threeq_plain','all_quarter_first','distance','inverse','ridge'):
        pack=build(d,store,lin if name=='ridge' else name)
        info=compare(d,pack)
        print(name,'samples',info['size'],'ceilings',info['train_test'],round(clock()-t,2),flush=True)
        out[name]=info
        for key in ('fixed','trained'):
            db=info[key]
            top=max(db,key=lambda k:sum(db[k][:5]))
            dev=max(db,key=lambda k:sum(db[k][5:]))
            print(' ',key,top,sum(db[top][:5]),sum(db[top][5:]),'best exposed',dev,sum(db[dev][5:]),flush=True)
    with (p/'repair-comparison.json').open('x') as f:json.dump(out,f)
if __name__=='__main__':run()
