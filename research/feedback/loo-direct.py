from optimistic import *
def verify(d,store,keys,name,saved):
    c0=clock()
    a,b,u,v=(keys[t] for t in name.split())
    rows,bad,counts=per(d,a,b,np.column_stack((u,v)),store)
    cells,_=add(rows,bad,0,1)
    x=np.unique(np.r_[0,cells[:,1],1+cells[:,2],P])
    y=np.unique(np.r_[0,cells[:,3],1+cells[:,4],P])
    pt=np.diff(x)[:,None]*np.diff(y)[None,:]
    n,m=len(x)-1,len(y)-1
    assert pt.sum()==P**2
    src=np.flatnonzero(~d.test)
    ref=np.full((n,m),2*len(src),np.int16)
    ext=np.full((n,m),2*int(d.test.sum()),np.int16)
    regions=[[] for _ in d.tags]
    for i,l,r,p0,p1,reward in cells.tolist():
        area=np.s_[x.searchsorted(l):x.searchsorted(r+1),y.searchsorted(p0):y.searchsorted(p1+1)]
        regions[i].append((area,reward))
        dest=ext if d.test[i] else ref
        dest[area]-=reward
    assert len(saved['info'])==len(src)+1
    for i,result in zip([None]+src.tolist(),saved['info']):
        part=np.zeros((n,m),np.int16)
        if i!=None:
            part.fill(2)
            for area,w in regions[i]:part[area]-=w
        assert part.min()>=0 and part.max()<=2
        f=ref-part
        val=f.min()
        win=f==val
        j,k=divmod(int(win.argmax()),m)
        hist=[int(pt[win&(part==r)].sum()) for r in range(3)]
        expected=dict(loss=int(val),counts=hist,chosen=[int(x[j]),int(y[k])],omitted_loss=None if i==None else int(part[j,k]),unresolved=None,external=[int(ext[win].min()),int(ext[win].max())])
        assert expected==result,(name,i,result,expected)
    print(name,n,m,n*m,'checked',len(src)+1,round(clock()-c0,3),flush=True)
def run():
    d=Dev()
    store=Store(d)
    mu=margins(d)
    keys=dict(zip(d.names,mu.T))
    keys['far']=np.full(len(d.q),10000000)
    keys['near']=-keys['far']
    for name,saved in json.load(open(p/'deletion.json')).items():verify(d,store,keys,name,saved)
if __name__=='__main__':run()
