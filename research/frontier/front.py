from pilot import *

def make_targets(t,score,kind):
    if kind=="all":return t.y,t.ok
    # One greedy completion for each node, no future dataset lookup at deployment.
    price=t.y.copy()
    good=t.ok.copy()
    for j in range(1,max(t.h)):
        for h in range(j+1,max(t.h)+1):
            ii=np.flatnonzero(t.h==h)
            if not len(ii):continue
            offset=t.starts[ii,None]
            nodes=np.arange(1<<(h-j),1<<(h+1-j))
            s=nodes+offset
            a=nodes*2+offset
            b=a+(score[a+1]<score[a])
            price[s]=price[b];good[s]=good[b]
    return price,good

def experience(t,score,kind):
    log=[]
    t.beam(score,log)
    target,ok=make_targets(t,score,kind)
    L=[]
    for depth,rows,block,last in log:
        i,j=np.triu_indices(4,k=1)
        x=block[:,i].ravel()
        y=block[:,j].ravel()
        label=target[x]-target[y]
        sign=ok[y]*1.-ok[x]
        L.append((np.repeat(rows,6),x,y,label,sign))
    return tuple(np.concatenate(v,axis=0) for v in zip(*L))

def train(t,X,group,history,mode,reg,stage=False):
    a,b,c,delta,same=history
    y=delta if mode=='small' else same if mode=='big' else delta+same
    mask=group[a]&(y!=0)
    def learn(m):
        x=X[b[m]]-X[c[m]]
        z=y[m]
        w=logistic(x,np.array(z>0,float),abs(z),reg)
        return w
    if not stage:
        return X@learn(mask)
    weights=[learn(mask&(t.left[b]==0)),learn(mask&(t.left[b]>0))]
    return np.where(t.left==0,X@weights[0],X@weights[1])

def main(t):
    masks=[~np.isin(t.tags,["cycle","surface","heat","aperture"]),~np.isin(t.tags,["heat","aperture"]),
           t.tags=="heat",t.tags=="aperture",np.full(len(t.h),True)]
    init=t.x[:,9]
    def stat(score):
        r=t.results(score)
        return [int(r[m].sum())for m in masks]
    print('baseline',stat(init),stat(t.x[:,14]),flush=True)
    for kind in ('greedy','all'):
        trace=experience(t,init,kind)
        for i in (0,1,4):
            best=[]
            for code in ('l','s','r','p'):
                transform=t.features(code)
                for separate,mode,reg in itertools.product((False,True),('both','big','small'),(.01,.5)):
                    fit=train(t,transform,masks[i],trace,mode,reg,separate)
                    w=fit/max(.0001,np.std(fit))
                    base=transform[:,9]/np.std(transform[:,9])
                    for a in (0,.25,1.,3.):
                        score=stat(w+a*base)
                        best.append((score,(code,separate,mode,reg,a)))
            for j in sorted({i,3,4}):
                if not masks[j].any():continue
                print(kind,i,"goal",j,'best',sorted(best,key=lambda z:-z[0][j])[:3],flush=True)
            print("simple",kind,i,[v for v in best if v[1] in [('l',False,'both',.01,0),('l',True,'both',.01,0),('l',True,'big',.01,0),('s',True,'both',.01,0)]],flush=True)

if __name__=='__main__':
    tick=process_time()
    t=Table(sys.argv[1:] or ["earlier"])
    main(t)
    print("CPU",process_time()-tick,flush=True)
