"""Prospects for pair-level preferences on exposed development trees."""
from front import *
LABELS=['sum','minmax','minmax-shared','tri','tri-shared','sum-diff','sum-shared','sketch','contrast']

def sets(t,moves):
    i,j=np.triu_indices(4,1)
    idx=np.arange(4)
    return moves[:,i],moves[:,j],np.broadcast_to(i//2==j//2,(len(moves),6))

def design(t,X,ids,kind,score):
    a,b,similar=sets(t,ids)
    left,right=X[a],X[b]
    lo,hi=np.minimum(left,right),np.maximum(left,right)
    if kind.startswith("sum"):features=[left+right]
    elif kind.startswith("minmax"):features=[lo,hi]
    else:
        features=[lo,hi]
        if kind.startswith("tri"):features.append(hi*lo)
        elif kind=="sketch":features.extend([abs(left-right),np.maximum(hi-.5,0)])
        elif kind=="contrast":
            select=(score[a]<score[b])[:,:,None]
            features=[np.where(select,left,right),np.where(select,right,left),hi-lo]
        else:raise ValueError(kind)
    if "shared" in kind:features.append(np.float64(similar)[:,:,None])
    if "diff" in kind:features.append(hi-lo)
    return np.concatenate(features,axis=2),a,b

def collect(t,X,behave,choice,method,kind):
    target,ok=make_targets(t,behave,choice)
    log=[]
    t.beam(behave,log)
    u=[];v=[];sample=[]
    for j,ids,moves,final in log:
        keep=~final
        if not keep.any():continue
        rows,a,b=design(t,X,moves[keep],kind,behave)
        y=np.minimum(target[a],target[b])
        fail=1.-np.logical_or(ok[a],ok[b])
        if method=="binary":cost=fail
        elif method=="continuous":cost=y
        else:cost=fail+y
        i,k=np.triu_indices(6,1)
        gap=cost[:,i]-cost[:,k]
        u.append((rows[:,i]-rows[:,k]).reshape(-1,rows.shape[-1]))
        v.append(gap.ravel());sample.append(np.repeat(ids[keep],len(i)))
    return tuple(map(np.concatenate,(u,v,sample)))

def trial(t,X,behave,final_score,kind,batch,mask,reg):
    x,y,sample=batch
    useful=mask[sample]&(y!=0)
    w=logistic(x[useful],np.array(y[useful]>0,float),abs(y[useful]),reg)
    paths=np.ones((len(t.h),2),np.int32)
    for depth,(idx,final) in enumerate(t.subsets):
        k=min(1<<depth,2)
        choices=(paths[idx,:k,None]*2+np.arange(2)).reshape(len(idx),-1)
        codes=t.starts[idx,None]+choices
        if final.any():
            seq=np.lexsort((choices[final],final_score[codes[final]]),axis=1)[:,:2]
            paths[idx[final]]=np.take_along_axis(choices[final],seq,axis=1)
        live=idx[~final]
        if not len(live):continue
        if depth==0:
            paths[live]=[2,3]
        else:
            data,a,b=design(t,X,codes[~final],kind,behave)
            select=(data@w).argmin(1)
            r=np.arange(len(select))
            paths[live]=np.sort(np.column_stack((a[r,select],b[r,select])),axis=1)-t.starts[live,None]
    hit=t.ok[t.starts[:,None]+paths]
    return 2.-np.sum(np.column_stack((hit[:,0],hit.any(axis=1))),axis=1)

def main(t):
    masks=[~np.isin(t.tags,["cycle","surface","heat","aperture"]),~np.isin(t.tags,["heat","aperture"]),
           t.tags=="heat",t.tags=="aperture",np.full(len(t.h),True)]
    init=t.x[:,9]
    x=t.features("s")
    def stat(f):return [int(f[m].sum())for m in masks]
    print("baseline",stat(2-t.results(init).sum(1)),flush=True)
    for choice in ("greedy","all"):
        trace=experience(t,init,choice)
        best=[]
        for method in ("mixed","binary"):
            last={i:train(t,x,masks[i],trace,"both" if method=="mixed" else "big",.01,True) for i in (0,1,4)}
            for kind in LABELS:
                batch=collect(t,x,init,choice,method,kind)
                for i in (0,1,4):
                    for reg in (.01,.1,1.):
                        f=trial(t,x,init,last[i],kind,batch,masks[i],reg)
                        best.append((stat(f),(kind,i,reg,method)))
                print(choice,method,kind,"train/hist/total (.01)",[x for x,w in best[-9:] if w[2]==.01],round(process_time()-tick,2),flush=True)
        for i in (0,1,4):
            rows=[r for r in best if r[1][1]==i]
            for j in sorted({i,3,4}):
                print(choice,i,"goal",j,'best',sorted(rows,key=lambda z:z[0][j])[:3],flush=True)
if __name__=='__main__':
    tick=process_time()
    main(Table(['earlier','fields']))
    print("CPU",process_time()-tick,flush=True)
