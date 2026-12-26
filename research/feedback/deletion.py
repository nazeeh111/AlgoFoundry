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
    from algofoundry.deletions import resolve, refits
    from dataclasses import asdict
    book=[{} for _ in src]
    ask=lambda i,x,y:proposals(src[i],x,y)
    t=clock()
    cert,history=learn(book,ask)
    ready=clock()
    partial=sum(map(len,book))
    fitted,log=resolve(book,ask)
    solved=clock()
    total=sum(map(len,book))
    def fulltree(i):
        h=int(d.size[i])-1
        a={}
        x=0
        while x<=Q:
            b=trial(i,x,None)
            (_,r),_=windows(b,Q)
            a[b.path]=b
            if not b.success:
                for j in winners(b.repair,Q):
                    t=x
                    while t<=r:
                        alt=trial(i,t,j)
                        a[alt.path]=alt
                        end,=([u for q,v,u in windows(alt,Q)[1] if q==j and v<=t<=u])
                        t=end+1
            x=r+1
        return encode(a.values())
    targets=[fulltree(i) for i in np.flatnonzero(d.test)]
    full=[fulltree(i) for i in src]
    old=clock()
    assert fitted==refits(full,settled=True)
    tm=clock()
    test=refits([encode(b.values()) for b in book],target=targets)
    after=clock()
    print(label,partial,total,'rounds',len(log)-1,'global',cert.loss,'test loss',test[0].external,flush=True)
    print('  shifted',sum(v.chosen!=test[0].chosen for v in test[1:]), 'unique weights',len(set(v.chosen for v in test[1:])),'sensitive',sum(sum(bool(c) for c in v.counts)>1 for v in test[1:]),flush=True)
    print('  held loss',sum(v.omitted_loss for v in test[1:]),'range',sum(min(k for k,c in enumerate(v.counts) if c) for v in test[1:]),sum(max(k for k,c in enumerate(v.counts) if c) for v in test[1:]),'external range',min(v.external[0] for v in test[1:]),max(v.external[1] for v in test[1:]),flush=True)
    print('  time',*[round(a,4) for a in (ready-t,solved-ready,tm-old,after-tm)],flush=True)
    return dict(full=partial,settled=total,info=[asdict(z) for z in test],log=log)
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
    with (p/'deletion.json').open('x') as g:json.dump(out,g)
if __name__=='__main__':main()
