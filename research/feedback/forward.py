from optimistic import *
from algofoundry.trace_fit import windows,winners
def compare(i,top,fn):
    first=0
    seen=set()
    def visit(x,j):
        r=fn(i,x,j)
        seen.add(r.path)
        return r
    x=0
    while x<=top:
        base=visit(x,None)
        first+=1
        (l,u),_=windows(base,top)
        assert l==x
        if not base.success:
            for j in winners(base.repair,top):
                a=l
                while a<=u:
                    q=visit(a,j)
                    b,=([r for k,v,r in windows(q,top)[1] if k==j and v<=a<=r])
                    a=b+1
        x=u+1
    return (first,len(seen))
def solve(d,base,rank,src,label):
    def trial(i,x,flip):
        h=int(d.size[i])-1
        k=0
        path=[]
        s=[]
        r=[]
        for z in range(h):
            pos=int(d.start[i])+k
            a,b=base[pos]
            bit=int(((Q-x)*a+x*b>0)!=(z==flip))
            path.append(bit)
            s.append((a,b))
            c,e=rank[pos]
            r.append((-c,-e) if bit else (c,e))
            k=2*k+1+bit
        ok=bool(d.good[i,k-int(d.num[i])])
        return Trial(tuple(path),tuple(s),ok,() if ok else tuple(r))
    def proposals(i,x,y):
        row=trial(i,x,None)
        yield row
        if not row.success:
            ranked=[a*(Q-y)+b*y for a,b in row.repair]
            yield trial(i,x,ranked.index(max(ranked)))
    t=clock()
    full=np.array([compare(i,Q,trial) for i in src]).sum(0).tolist()
    print(label,full,round(clock()-t,3),flush=True)
    out={}
    for mode in ('original','bounded','recent','step','staged'):
        t=clock()
        groups=[[] for i in src]
        book=[{} for i in src]
        loss_cap=2*len(src)+1
        joins=[]
        for step in range(1000):
            info=minimum(b for group in groups for b in group)
            if info.least==len(src):break
            remain=[i for i,g in enumerate(groups) if not point(g,info.x,info.y)[1]]
            if mode in ('step','recent','staged'):
                def cost(i):
                    stored=list(book[i].values())
                    f=sum(not r.success for r in stored)
                    a=sum(r.success for r in stored)
                    return (-int(bool(f)),-f,a,-int(d.size[src[i]]))
                remain.sort(key=cost)
            lb=info.loss
            new=0
            limit=max(0,loss_cap-lb)+1
            for i in remain:
                score=point(groups[i],info.x,info.y)[0]
                for r in proposals(src[i],info.x,info.y):
                    if r.path in book[i]:continue
                    book[i][r.path]=r
                    new+=1
                    groups[i]=encode(book[i].values())
                    k,done=point(groups[i],info.x,info.y)
                    lb+=k-score
                    score=k
                    if lb>loss_cap and mode!='original':break
                if lb>loss_cap and mode!='original':break
                if mode=='staged' and step>0 and new>=max(12,limit):break
                if mode=='step' and step>0 and new>=max(4,limit//3):break
            if all(point(g,info.x,info.y)[1] for g in groups):
                loss_cap=min(loss_cap,lb)
            joins.append([info.loss,len(remain),new,lb,loss_cap])
        assert step<999
        must=len(src)+sum(not next(proposals(i,info.x,info.y)).success for i in src)
        total=sum(map(len,book))
        out[mode]={'time':round(clock()-t,3),'trials':total,'rounds':joins,'info':list(info)}
        print(' ',mode,step,total,must,'LB',info.loss,'ratio',round(total/full[1],4),'cpu',round(clock()-t,3),flush=True)
    assert all(row['info']==out['original']['info'] for row in out.values())
    return dict(methods=out,full=full,must=must)
def main():
    d=Dev()
    mu=margins(d)
    keys=dict(zip(d.names,mu.T))
    keys['far']=np.full(len(d.q),10000000)
    keys['near']=-keys['far']
    via=json.load(open(p/'optimistic.json'))
    out={}
    for name in via:
        a,b,c,e=(keys[j] for j in name.split())
        out[name]=solve(d,np.column_stack((a,b)).tolist(),np.column_stack((c,e)).tolist(),np.flatnonzero(~d.test).tolist(),name)
    with (p/'forward.json').open('x') as g:json.dump(out,g)
if __name__=='__main__':main()
