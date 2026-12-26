from os import environ
from pathlib import Path
from time import process_time as clock
from fractions import Fraction as F
import numpy as np
from algofoundry.adjacent_model import losses,targets
from algofoundry.adjacent_signals import Sensors,FEATURES
from algofoundry.adjacent import chain,tree
from algofoundry.rounding import frame,nearest
from algofoundry.scan_search import read
from algofoundry.round_space import Request,exchange
from algofoundry.prediction import Prediction
from algofoundry.response_solver import real
from algofoundry.adjacent_signals import expand
from algofoundry.adjacent_data import digest
folder=Path(environ["AF_PILOT_OUT"])
def spfeats(K,v,step,sensors,y):
    w,c,_,children=sensors.options(K,step,v,y,False)
    b=sensors.columns[K+1:]
    u=np.sqrt((b*b).sum(0)/12.)
    d=step.next_den
    rem=sensors.order[K+1:]
    left=sorted(rem)
    idx=[left.index(i) for i in rem]
    e=np.array([[(nearest(x[j],d)*d-x[j])/d for j in idx] for x in children])
    p=np.sqrt(e**2@(b*b))
    front=e[:,:1]*b[0]
    z=np.asarray([front,e@b,(e/(1+np.arange(len(rem))))@b,np.sin(2*np.pi*e)@b/6.])
    amt=np.stack([np.broadcast_to(u,p.shape),p,abs(front)])
    beta=np.asarray([-.5,.25,.5,.75])
    moves=c+z[:,None]*beta[None,:,None,None]
    g=sensors.delta
    obj=np.concatenate([np.abs(moves)[None],np.maximum(np.abs(moves)[None],amt[:,None,None]*.66)],axis=0)
    a=(obj-moves[None]*g).sum(-1).reshape(-1,2)
    return np.round(np.column_stack((w,a.T)),7),children,c
names=list(FEATURES)+[f'{direction}_{scale}_{var}' for var in ['plain','uniform','phase','first'] for direction in ['first','all','damp','smooth'] for scale in ('minus','quarter','half','threeq')]
def build(opt,C):
    sched=chain(frame(opt),C)
    sensors=Sensors.make(opt,C,sched)
    means,path=sched
    pending=[(means,sensors.root)]
    q=[]
    h=[]
    for k,item in enumerate(path[:-1]):
        nexts=[]
        for v,y in pending:
            a,ch,signals=spfeats(k,v,item,sensors,y)
            nexts.extend(zip(ch,signals))
            q.append(a)
            h.append(len(path)-k-1)
        pending=nexts
    return np.array(q),h,sched
def run():
    out=folder/'signed'
    out.mkdir(exist_ok=True)
    t=clock()
    files=sorted(Path("results/marginal-source").glob("*-*.json"))+sorted(Path("results/marginal-panel").glob("*-*.json"))
    assert len(files)==642
    for i,p in enumerate(files,1):
        file=out/(p.stem+'.npz')
        d=read(p)
        source=i<=462
        if source:
            r=d
            spec=Request.parse(d['spec'])
            bits=d['bits']
        else:
            spec=Prediction.parse(d['spec'])
            bits=d["reference"]["proof"]["bits"]
        if file.exists():
            with np.load(file,allow_pickle=False) as memo:
                assert memo["bits"]==bits and memo["key"]==p.stem
                assert memo['q'].shape==(2**(spec.size-1)-1,2,len(names))
            continue
        opt=exchange(spec) if source else real(spec)[0]
        C=1<<bits
        q,h,sched=build(opt,C)
        if source:
            # Rebuild the earlier cache and check its recorded identity.
            sensors=Sensors.make(opt,C,sched)
            signal=np.concatenate(expand(sensors,sched,True))
            legacy=np.concatenate(expand(sensors,sched))
            assert digest(signal.astype("<f8").tobytes()+legacy.astype("<f8").tobytes())==d['digest']
            assert list(tree(opt,C,sched)[1])==d["costs"]
            assert np.array_equal(q[:,:,:len(FEATURES)],legacy)
            assert F(d['real'])==opt.real and F(d['limit'])==opt.limit
        else:
            _,costs,leaves=tree(opt,C,sched)
            r=dict(real=str(opt.real),limit=str(opt.limit),bits=bits,costs=costs)
            assert list(map(int,leaves[int(''.join(map(str,d['actors']['learn-288-101']['choices'])),2)]))==d['actors']['learn-288-101']['coords']
        costs=np.asarray([float(F(x)/C/opt.real-1)/float(F(spec.tolerance)) for x in r['costs']])
        ok=np.asarray([x<=opt.limit*C for x in r['costs']])
        assert len(costs)==1+len(q)
        with file.open('xb') as f:
            np.savez(f,q=q,h=np.array(h),names=np.array(names),key=p.stem,tag=spec.family,bits=bits,valid=ok,costs=costs,labels=targets(losses(r,"learn")),scale=float(opt.real))
        if i%20==0 or i==len(files):print(i,p.stem,round(clock()-t,2),flush=True)
if __name__=='__main__':run()
