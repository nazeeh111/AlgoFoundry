from dev import *
def trajectory(d,x):
    # Return base path. Each slot j is indexed by number of coordinate decisions left.
    s=d.size-1
    ii=np.zeros((len(s),8),dtype=int)-1
    a=np.zeros(len(s),int)
    for j in range(7,0,-1):
        avail=s>=j
        k=d.start[avail]+a[avail]
        ii[avail,j]=k
        a[avail]=a[avail]*2+1+(x[k]>1e-7)
    return ii,a-d.num
def state(d,w):
    q=d.q[:,:,w]
    diff=q[:,0]-q[:,1]
    ii,y=trajectory(d,diff)
    # Flip the base action at j, use the base thereafter.
    counter=np.zeros(ii.shape,int)-1
    for j in range(2,8):
        idx=np.flatnonzero(ii[:,j]>=0)
        u=ii[idx,j]
        first=2*u-d.start[idx]+1
        k=first+(diff[u]<=1e-7)
        for k2 in range(1,j):
            k=2*k-d.start[idx]+1+(diff[k]>1e-7)
        counter[idx,j]=k-d.start[idx]-d.num[idx]
    good=d.good[np.arange(len(y)),y]
    alt=d.good[np.arange(len(y))[:,None],counter] & (counter>=0)
    edge=alt.astype(int)-good[:,None].astype(int)
    edge[counter<0]=0
    return q,diff,ii,y,edge
def scores(d,ii):
    r=ii.clip(min=0)
    g=d.q[r]
    d1=g[:,:,0]-g[:,:,1]
    return g,d1
def feats(d,st):
    q,diff,idx,base,edge=st
    g,ks=scores(d,idx)
    r=idx.clip(min=0)
    u=np.minimum(2*r-d.start[:,None]+1,d.start[:,None]+d.num[:,None]-2).clip(min=0)
    bad=idx<0
    a,b=q[r,0],q[r,1]
    pref=(a-b>1.e-7)
    aug=d.q[u].min(axis=2)-d.q[u+1].min(axis=2)
    probes=aug>1.e-7
    changes=np.where(probes!=pref[:,:,None],edge[:,:,None],0)
    hints=dict(gap=abs(a-b),relative=abs(a-b)/(a+b+.5),scaled=abs(a-b)/(a+b+1e-7),close=np.minimum(a,b),
               risk=-np.minimum(a,b),danger=-np.maximum(a,b),stress=abs(1.-np.maximum(a,b)),
               uncertainty=-np.mean((ks>1.e-7)!=pref[:,:,None],axis=-1),first=-pref.astype(float))
    for c in [0,1,20,23,24,26]:
        hints['adv'+str(c)]=np.where(pref,1.,-1.)*ks[:,:,c]
    return hints,changes

def batchfit(d,source,st,output,who,base_idx,probes):
    q,diff,idx,base,edge=st
    hints,changes=feats(d,st)
    basehits=d.good[np.arange(len(base)),base].astype(int)
    src=np.flatnonzero(source)
    act=(idx>=0)
    print('BASE',d.names[base_idx],int(basehits[src].sum()),int(basehits[d.test].sum()),
           'ceiling',int((basehits+edge.max(axis=1))[src].sum()),int((basehits+edge.max(axis=1))[d.test].sum()),flush=True)
    for h0 in (2,3,4,5):
        last=np.minimum(d.size-1,h0)
        changes0=changes[np.arange(len(idx)),last,:][:,probes]
        shape=changes0.shape
        def evalgain(m):
            return np.stack([m[d.tags==j].sum(0) for j in range(7)])
        initial=evalgain(changes0+basehits[:,None])
        for grip,v in list(hints.items())+[('fixed',np.ones_like(idx,dtype=float)*10)]:
            if grip=='fixed':
                test=initial
                score=test[:5].sum(0)
                cut=np.full(len(probes),-float('inf'))
            else:
                # As threshold rises an earlier decision replaces the last used one.
                # Keep only prefix records. Scores tie to the decision made first.
                mask=act&(np.arange(8)[None,:]>last[:,None])
                row,col=np.nonzero(mask)
                order=np.lexsort((-col,v[row,col]))
                row,col=row[order],col[order]
                current=last.copy()
                costs=[]
                cutoffs=[]
                for i,j in zip(row,col):
                    old=current[i]
                    if old>=j:continue
                    current[i]=j
                    if source[i]:
                        costs.append(changes[i,j,probes]-changes[i,old,probes])
                        cutoffs.append(v[i,j])
                if not costs:continue
                z=np.asarray(cutoffs)
                ends=np.flatnonzero(np.r_[z[1:]!=z[:-1],True])
                delta=np.cumsum(costs,axis=0)[ends]
                steps=np.vstack((np.zeros(len(probes),int),delta))
                select=np.argmax(steps,axis=0)
                limits=np.r_[-float('inf'),z[ends]]
                cut=limits[select]
                cand=np.where(mask[:,:,None]&(v[:,:,None]<=cut),np.arange(8)[None,:,None],0)
                at=np.maximum(last[:,None],cand.max(axis=1))
                outcomes=basehits[:,None]+changes[np.arange(len(idx))[:,None],at,np.array(probes)[None,:]]
                test=evalgain(outcomes)
                score=test[:5].sum(0)
                assert np.array_equal(score,initial[:5].sum(0)+steps.max(axis=0))
            for j,vv in enumerate(probes):
                output.append([who,d.names[base_idx],d.names[vv],h0,grip,float(cut[j]) if np.isfinite(cut[j]) else None,int(score[j]),int(test[5:,j].sum()),*test[:,j].tolist()])
def run():
    t=clock()
    d=Dev()
    output=[]
    order=np.argsort(-d.accuracy(d.q[:,0]-d.q[:,1])[:5].sum(axis=0))
    bases=list(order[:15])+[d.names.index(x) for x in ('first_threeq_plain','damp_threeq_plain','first_threeq_first','damp_threeq_first','all_quarter_first','residual','first-1','inverse','phase-0.75')]
    for i in dict.fromkeys(bases):
        batchfit(d,~d.test,state(d,i),output,'old',i,list(range(len(d.names))))
    print('duration',clock()-t)
    with (p/'ticket-out.json').open('x') as f:json.dump(output,f,separators=(',',':'))
    for a in ['fixed','adaptive']:
        pool=[r for r in output if (r[4]=='fixed')==(a=='fixed')]
        print(a,len(pool),flush=True)
        for k in [6,7]:print(sorted(pool,key=lambda e:-e[k])[:2],flush=True)
if __name__=="__main__":run()
