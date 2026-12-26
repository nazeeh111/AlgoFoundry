from cells import *
from algofoundry.trace_fit import Trial,learn,Box,minimum,encode,point
from rect import per,add
from repair import Store

def pilot(d,m,n,a,b,u,v,store):
    sc=np.column_stack((a,b))
    rank=np.column_stack((u,v))
    first=np.array([tuple() for _ in d.tags])
    def item(i,path):
        loc=int(d.start[i])
        j=0
        s=[]
        r=[]
        for c in path:
            s.append(tuple(map(int,sc[loc+j])))
            r.append(tuple(map(int,rank[loc+j]*(1-2*c))))
            j=j*2+1+c
        ok=bool(d.good[i,int(j-d.num[i])])
        return Trial(tuple(path),tuple(s),ok,() if ok else tuple(r))
    def run(i,x,y):
        def walk(flip):
            path=[]
            h=int(d.size[i])-1
            j=int(0)
            for k in range(h):
                a,b=sc[int(d.start[i])+j]
                bit=int(bool((Q-x)*a+x*b>0)!=(k==flip))
                path.append(bit)
                j=2*j+1+bit
            return item(i,path)
        first=walk(None)
        if first.success:return [first]
        rank=[(Q-y)*a+y*b for a,b in first.repair]
        return [first,walk(rank.index(max(rank)))]
    src=np.flatnonzero(~d.test)
    dev=np.flatnonzero(d.test)
    book=[{} for _ in src]
    t=clock()
    cert,history=learn(book,lambda i,x,y:run(src[i],x,y))
    ns=sum(map(len,book))
    score=lambda data: [sum(r[0].success for r in data),sum(r[-1].success for r in data)]
    train=score([run(i,cert.x,cert.y) for i in src])
    valid=score([run(i,cert.x,cert.y) for i in dev])
    print(m,n,train,valid,ns,len(history),'loss',cert.loss,'count',cert.count,'choice',cert.x,cert.y,'t',round(clock()-t,3),flush=True)
    print(' ',[z['fresh'] for z in history][:50],flush=True)
    rows,bad,counts=per(d,a,b,rank,store)
    data,use=add(rows,bad,0,1)
    full=minimum(Box(l,r,j,k,-value,0) for i,l,r,j,k,value in data.tolist() if not d.test[i])
    assert 2*len(src)+full.loss==cert.loss and full.count==cert.count and (full.x,full.y)==(cert.x,cert.y),(full,cert)
    trainboxes=[b for part in book for b in encode(part.values())]
    shift=minimum([b._replace(known=0) for b in trainboxes]+[Box(l,r,j,k,0,value) for i,l,r,j,k,value in data.tolist() if d.test[i]])
    print('  dev range',shift.least,shift.most,round(shift.total/shift.count,3),'t',round(clock()-t,3),flush=True)
    return dict(source=train,dev=valid,trials=ns,history=history,shift=shift._asdict())
def run():
    d=Dev()
    store=Store(d)
    mu=margins(d)
    keys=dict(zip(d.names,mu.T))
    keys['far']=np.full(len(d.q),10000000)
    keys['near']=-keys['far']
    ff='first_threeq_plain'
    schedules=[
      (ff,'inverse',ff,'distance'), (ff,'far',ff,'distance'),
      (ff,'near',ff,'residual'), (ff,'damp_threeq_first',ff,'inverse'),
      ('inverse',ff,'distance',ff), ('distance',ff,'distance',ff),
      ('first_threeq_phase','smooth_threeq_plain',ff,'inverse'),
      ('damp_threeq_first','all_minus_plain',ff,'inverse'),
    ]
    out={}
    for name in schedules:
        out[' '.join(name)]=pilot(d,*name[:2],*(keys[j] for j in name),store)
    with (p/'optimistic.json').open('x') as g:json.dump(out,g)
if __name__=='__main__':run()
