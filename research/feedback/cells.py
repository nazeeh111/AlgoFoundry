from dev import *
P=65536
Q=P-1

def margins(d,kind='rel'):
    q=d.q.copy()
    q[:,:,2:23]+=q[:,:,:1]
    A,B=q[:,0],q[:,1]
    X=A-B
    if kind=='rel':X=X/(A+B+.05)
    if kind=='bracket':X=X/(A+B+1.0)
    if kind=='log':X=np.log1p(A)-np.log1p(B)
    return np.rint(X*1e7).astype(np.int64)

def leaves(d,a,b):
    # Closed discrete cells with near ties.
    active=np.flatnonzero((a>0)!=(b>0))
    change=np.full(len(a),P,np.int64)
    aa=a[active]
    change[active]=1+(abs(aa)*Q-(aa>0))//abs(aa-b[active])
    high=np.where(a>0,1,0)
    left=np.zeros((len(d.tags),128),np.int64)
    right=np.full_like(left,-1);right[:,0]=Q
    for depth in range(7):
        n=1<<depth
        k=np.flatnonzero(d.num>=2*n-1)
        level=d.start[k,None]+(n-1)+np.arange(n)
        first=high[level]
        split=change[level]
        low=left[k,:n];hi=right[k,:n]
        mid0=np.minimum(hi,split-1)
        mid1=np.maximum(low,split)
        left[k,:n*2:2]=np.where(first,mid1,low)
        left[k,1:n*2:2]=np.where(first,low,mid1)
        right[k,:n*2:2]=np.where(first,hi,mid0)
        right[k,1:n*2:2]=np.where(first,mid0,hi)
    assert np.array_equal(np.maximum(right-left+1,0).sum(axis=1),np.full(len(a) and len(d.tags),P))
    return left,right

def draw(lo,hi):
    return np.bincount(lo,minlength=P+1)[:-1]-np.bincount(hi+1,minlength=P+1)[:-1]
def best(d,left,right,source):
    mask=(left<=right)&d.good
    ok=mask&source[:,None]
    hit=np.cumsum(draw(left[ok],right[ok]))
    b=np.flatnonzero(hit==hit.max())
    best=b[len(b)//2]
    return best,((left<=best)&(right>=best)&mask).any(axis=1)
def try_phase(d,L,R,t,s=None):
    active=(L<=t)&(R>=t)
    assert np.all(active.sum(1)==1)
    ok=(d.good&active).any(axis=1)
    l=(L*active).sum(1)
    h=(R*active).sum(1)
    count=P-(h-l+1)
    can=(L<=R)&d.good&~ok[:,None]
    start=np.where(L>h[:,None],L-(P-count)[:,None],L)
    a=(start*P+count[:,None]-1)//np.maximum(count[:,None],1)
    b=((start+R-L+1)*P-1)//np.maximum(count[:,None],1)
    if s is None:
        ix=can&(~d.test[:,None])
        hits=np.cumsum(draw(a[ix],b[ix]))
        top=np.flatnonzero(hits==hits.max())
        s=top[len(top)//2]
    second=(((a<=s)&(b>=s))&can).any(axis=1)
    return s,ok|second
def brief(d,a,b):
    L,R=leaves(d,a,b)
    viable=L<=R
    can=(viable&d.good).any(1)
    n=viable.sum(1)
    t,one=best(d,L,R,~d.test)
    s,two=try_phase(d,L,R,t)
    cnt=lambda z:[int(z[~d.test].sum()),int(z[d.test].sum())]
    return [t,s,cnt(n),cnt(can),cnt(one),cnt(two)]
def run():
    start=clock()
    d=Dev()
    names=list(d.names)
    X=margins(d)
    seeds=['first_threeq_plain','damp_threeq_plain','damp_threeq_first','first_threeq_phase',
           'residual','penalty' if 'penalty' in names else 'phase-0.75',
           'inverse','quadratic','all_quarter_first','distance']
    out={}
    for k in seeds:
        i=names.index(k)
        sample={}
        for j,t in enumerate(names+['constant','other']):
            b=X[:,j] if j<len(names) else np.ones(len(X),np.int64)*(-10000000 if t=='constant' else 10000000)
            sample[t]=brief(d,X[:,i],b)
        out[k]=sample
        for target in (0,1):
            name=max(sample,key=lambda key:(sample[key][5][target],sample[key][4][target],-sample[key][2][target]))
            print(k,'src' if target==0 else 'dev',name,sample[name],round(clock()-start,1),flush=True)
    with (p/'cells-summary.json').open('x') as fp:json.dump(out,fp,default=int)
if __name__=='__main__':run()
