from cells import *
from repair import Store
from collections import defaultdict
def per(d,a,b,m,store):
    # low-parameter action, then first value at which the opposite is taken
    change=np.full(len(a),P,np.int64)
    active=(a>0)!=(b>0)
    aa=a[active]
    change[active]=1+(abs(aa)*Q-(aa>0))//abs(aa-b[active])
    cuts=change.tolist()
    high=(a>0).tolist()
    rows=[]
    bad=[]
    Y=[]
    counts=[]
    for i,s in enumerate(d.start):
        s=int(s)
        h=int(d.size[i]-1)
        n=(1<<h)-1
        term,g,B,jumps,residual=store.cases[i]
        def enumerate_cells(v,L,R,edges):
            if v>=n:
                yield v-n,L,R,edges
                return
            cut=cuts[s+v]
            k=int(high[s+v])
            if L<cut:yield from enumerate_cells(v*2+1+k,L,min(R,cut-1),edges+[(v,k)])
            if R>=cut:yield from enumerate_cells(v*2+2-k,max(cut,L),R,edges+[(v,1-k)])
        tried=set()
        first=0
        trace=0
        for leaf,x1,x2,hist in enumerate_cells(0,0,Q,[]):
            tried.add(leaf)
            first+=1
            if d.good[i,leaf]:
                rows.append((i,x1,x2,0,Q,2))
                continue
            edges=np.array(hist)
            sign=1-2*edges[:,1]
            r=edges[:,0]
            z=m[r+s]*sign[:,None]
            v1=(abs(term[leaf])-g*term[leaf]).sum()
            change=B[:-1]*(sign*jumps[r])[:,None]
            # objective change per unit step in actual response at observed failure
            prod=np.sum((np.sign(term[leaf])-g)*change,axis=1)
            scale=np.sum(abs(change),axis=1)
            m1=term[leaf]+.5*change
            ss=(abs(m1)-g*m1).sum(axis=1)
            cost=np.asarray([-(ss-v1),-prod/np.maximum(scale,1e-10),-(ss-v1)/np.maximum(scale,1e-10),-prod, np.arange(h)/7.,sign,abs(residual[r])]).T
            features=np.column_stack([z,np.rint(cost*1e7).astype(np.int64)])
            ix=[]
            for j,(v,k) in enumerate(hist):
                temp=[]
                for q,L,R,_ in enumerate_cells(2*v+2-k,x1,x2,[]):
                    temp.append((L,R,q,int(d.good[i,q])))
                    tried.add(q)
                    trace+=1
                ix.append(temp)
            bad.append((i,features.tolist(),ix))
        counts.append((first,len(tried),trace))
    return rows,bad,counts
def win(u,v,j):
    lo=0
    hi=Q
    for r in range(len(u)):
        if r==j:continue
        a=(u[j]-u[r])*Q-(j>r)
        b=(v[j]-v[r])-(u[j]-u[r])
        if b>0:lo=max(lo,-(a//b))
        elif b<0:hi=min(hi,a//(-b))
        elif a<0:return
        if lo>hi:return
    return lo,hi
def add(rows,bad,p,q):
    out=rows.copy()
    use=0
    for i,feat,options in bad:
        a=[f[p] for f in feat];b=[f[q] for f in feat]
        for j,paths in enumerate(options):
            interval=win(a,b,j)
            if interval:
                use+=len(paths)
                y1,y2=interval
                out.extend((i,L,R,y1,y2,1) for L,R,leaf,ok in paths if ok)
    return np.asarray(out),use
def sweep(data,subset):
    # Exposed diagnostic only, numpy compressed elementary bins.
    keep=data[subset[data[:,0]]]
    y={0,P}
    updates=defaultdict(list)
    for _,l,r,a,b,z in keep.tolist():
        y.update([a,b+1])
        updates[l].append((a,b+1,z))
        updates[r+1].append((a,b+1,-z))
    y=sorted(y)
    where={v:i for i,v in enumerate(y)}
    v=np.zeros((3,len(y)-1),dtype=int)
    x=sorted(set(updates)|{0,P})
    best=[(-1,)]*3
    for l,r in zip(x,x[1:]):
        for a,b,z in updates[l]:
            region=slice(where[a],where[b])
            v[0,region]+=z
            v[1,region]+=(1000+int(abs(z)==2))*(1 if z>0 else -1)
            v[2,region]+=(1+1000*int(abs(z)==2))*(1 if z>0 else -1)
        for k,scores in enumerate(v):
            t=scores.max()
            if t>=best[k][0]:
                active=np.flatnonzero(scores==t)
                loc=active[np.diff(y)[active].argmax()]
                a,b=y[loc],y[loc+1]
                cand=(t,(b-a)*(r-l),(l+r-1)//2,(a+b-1)//2)
                best[k]=max(best[k],cand)
    return [tuple(map(int,b[2:])) for b in best]
def summary(d,data,t,k):
    z=np.zeros(len(d.tags),int)
    keep=(data[:,1]<=t)&(t<=data[:,2])&(data[:,3]<=k)&(k<=data[:,4])
    index,score=data[keep][:,[0,5]].T
    assert len(index)==len(set(index))
    z[index]=score
    return [[int(np.count_nonzero(z[mask]==2)),int(np.count_nonzero(z[mask]))] for mask in (~d.test,d.test)]
def run():
    d=Dev()
    t=clock()
    store=Store(d)
    x=margins(d)
    extra=np.full(len(x),10000000,np.int64)
    scores=dict(zip(d.names,x.T))
    scores.update(near=-extra,far=extra)
    roles=['first_threeq_plain','damp_threeq_first','residual','inverse','distance','quadratic','first_threeq_phase','damp_threeq_plain']
    rnames=roles+['halfstep','slope','relative','derivative','depth','action','offset']
    m=np.column_stack([scores[k] for k in roles])
    stack=[
        ('first_threeq_plain','far'),('first_threeq_plain','near'),
        ('first_threeq_plain','first_threeq_phase'),('first_threeq_plain','damp_threeq_first'),
        ('first_threeq_plain','inverse'),('first_threeq_plain','all_minus_plain'),
        ('damp_threeq_first','all_minus_plain'),('first_threeq_phase','smooth_threeq_plain'),
        ('damp_threeq_first','far'),('first_threeq_plain','damp_threeq_plain'),
        ('damp_threeq_plain','uniform-0.5'),('first_threeq_plain','residual'),
        ('first_threeq_plain','all_quarter_first'),('first_threeq_plain','first_threeq_plain')]
    results={}
    for f,g in stack:
        rows,bad,counts=per(d,scores[f],scores[g],m,store)
        results[f+'/'+g]=v={'count':np.sum(counts,axis=0).tolist(),'pairs':{}}
        for j in [0,1,2,3,4,5,6,7]:
            for h in range(j+1,len(rnames)):
                if j>=2 and h not in (8,9,10,11):continue
                data,use=add(rows,bad,j,h)
                best=sweep(data,~d.test)
                pairs=v['pairs'][rnames[j]+'/'+rnames[h]]={'tries':use,'outputs':[]}
                for a,b in best:
                    pairs['outputs'].append([a,b,*summary(d,data,a,b)])
        def top(code):
            return max(((tuple(code(u)),name,u) for name,c in v['pairs'].items() for u in c['outputs']))
        src=top(lambda u:(sum(u[2]),u[2][1]))
        dev=top(lambda u:(sum(u[3]),u[3][1]))
        trial=top(lambda u:(u[3][1],sum(u[3])))
        print(f,g,v['count'],round(clock()-t,1),'\n ',src[1:],'\n ',dev[1:],'\n ',trial[1:],flush=True)
    with (p/'rect.json').open('x') as fp:json.dump(results,fp)
if __name__=='__main__':run()
