from optimistic import *
from algofoundry.trace_fit import learn,Trial
from functools import lru_cache
from collections import defaultdict

SM=1000000
WM=100000
names=('residual','floor','phase-1','uniform-1','first-1','distance','quadratic','inverse','absolute',
       'first_threeq_plain','first_half_plain','first_threeq_phase','first_threeq_first',
       'all_quarter_first','damp_threeq_plain','damp_threeq_first','damp_threeq_phase','all_minus_plain','far')
extra=('position','time','last','action','half','slope','direction','slopeRelative')

def dot(a,b):
    return sum(u*v for u,v in zip(a,b))
def unit(name,features):
    return [WM*int(f==name) for f in features]
def join(prev,proposed,t):
    return [(Q-t)*u+t*v for u,v in zip(prev,proposed)]
def blend(endpoint,den):
    return [int(v)*den for v in endpoint]
def new_scale(w):
    return np.rint(w/max(1e-9,abs(w).sum())*WM).astype(int).tolist()
def ask_cost(c,ok,form):
    if form=='binary':return float(not ok)
    if form=='continuous':return c/(1.+c)
    return float(not ok)+.5*c/(1.+c)

class Geometry:
 def __init__(self,d):
    self.data=d
    self.last=Store(d)
    x=margins(d)/10.
    m=len(names)
    self.raw=[np.full(len(x),SM) if k=='far' else x[:,d.names.index(k)] for k in names]
    self.features=np.rint(np.column_stack(self.raw)).astype(np.int64).tolist()
    self.logs=[set() for _ in d.start]
    self.ts=0
    self.names=names+extra
 def clear(self):self.logs=[set() for _ in self.data.start]
 @lru_cache(maxsize=None)
 def describe(self,i,path):
    index=0
    ids=[]
    heading=[]
    for act in path:
        ids.append(index)
        heading.append(self.features[int(self.data.start[i])+index])
        index=index*2+1+act
    leaf=index-int(self.data.num[i])
    cost=self.data.cost[i,leaf]
    ok=bool(self.data.good[i,leaf])
    if ok:return heading,None,cost,ok
    term,g,B,jumps,residual=self.last.cases[i]
    response=term[leaf]
    h=len(path)
    sign=1-2*np.asarray(path)
    change=B[:-1]*(sign*jumps[ids])[:,None]
    impact=np.sum((np.sign(response)-g)*change,axis=1)
    steps=np.sum(abs(change),axis=1)
    mid=response+.5*change
    halfway=(abs(mid)-mid*g).sum(axis=1)
    k=np.arange(h)
    more=np.column_stack([k/7.,(h-k)/7,1./(h-k),np.array(path),
                         (cost-halfway)/(.1+abs(halfway-cost)),
                         -impact/np.maximum(steps,1e-10),-impact/(1+abs(impact)),
                         (cost-halfway)/np.maximum(steps,1e-10)])
    rank=np.column_stack([np.asarray(heading)*sign[:,None],np.rint(more*SM)]).astype(np.int64).tolist()
    return heading,rank,cost,ok
 def train(self,src,old,a,old_r,r,den,cap=True):
    b,c=blend(a,den),blend(r,den)
    @lru_cache(maxsize=None)
    def score(index):
        feat=self.features[index]
        return dot(feat,old),dot(feat,b)
    def record(i,p):
        decision,rank,cost,ok=self.describe(i,p)
        scales=tuple((dot(f,old),dot(f,b)) for f in decision)
        tie=tuple((dot(f,old_r),dot(f,c)) for f in rank) if not ok else ()
        return Trial(p,scales,ok,tie)
    books=[{p:record(i,p) for p in sorted(self.logs[i])} for i in src]
    def query(index,x,y):
        i=src[index]
        start=int(self.data.start[i])
        h=int(self.data.size[i])-1
        def walk(j):
            actions=[]
            z=0
            for k in range(h):
                u,v=score(start+z)
                bit=int(((Q-x)*u+x*v>0)!=(k==j))
                actions.append(bit)
                z=z*2+1+bit
            p=tuple(actions)
            self.logs[i].add(p)
            return record(i,p)
        first=walk(None)
        yield first
        if not first.success:
            rank=[(Q-y)*u+y*v for u,v in first.repair]
            yield walk(rank.index(max(rank)))
    opt,info=learn(books,query,capped=cap)
    return join(old,b,opt.x),join(old_r,c,opt.y),den*Q,dict(best=opt._asdict(),n=sum(map(len,books)),calls=sum(r['fresh'] for r in info),rounds=len(info)-1)
 def prop(self,src,mode='mixed',reg=.1,aug='rank'):
    A=[]
    B=[]
    y=[]
    z=[]
    for i in src:
        prefix={}
        samples=sorted(self.logs[i])
        for path in samples:
            features,rank,cost,ok=self.describe(i,path)
            u=ask_cost(cost,ok,mode)
            for j,c in enumerate(path):
                key=path[:j]
                values=prefix.setdefault(key,[features[j],None,None])
                if values[c+1] is None or values[c+1]>u:values[c+1]=u
        for f,a,b in prefix.values():
            if a is not None and b is not None and a!=b:
                A.append(f)
                y.append(a-b)
        for path in samples:
            features,rank,cost,ok=self.describe(i,path)
            if ok:continue
            outcome=[]
            for j,c in enumerate(path):
                result=prefix[path[:j]][2-c]
                if result is not None:outcome.append((j,result))
            for j,(loc,w) in enumerate(outcome):
                for down,v in outcome[:j]:
                    if w==v:continue
                    B.append([a-b for a,b in zip(rank[loc],rank[down])])
                    z.append((v-w)/max(1,len(outcome)-1))
    def solve(x,y,s):
        X=np.asarray(x)/SM
        t=np.asarray(y)
        if not len(t):return np.zeros(s)
        return linear(X,t,reg)
    a=solve(A,y,len(names))
    b=solve(B,z,len(self.names))
    if aug=='shared':
        b=np.r_[a,np.zeros(len(extra))]
    elif aug=='plain':
        b=solve([v[:-4] for v in B],z,len(self.names)-4)
        b=np.r_[b,np.zeros(4)]
    return new_scale(a),new_scale(b),dict(nodes=len(y),pairs=len(z))
 def measure(self,w,r):
    d=self.data
    result=[]
    for i in range(len(d.keys)):
        n=int(d.size[i]-1)
        st=int(d.start[i])
        def walk(flip):
            z=0
            path=[]
            for j in range(n):
                c=int((dot(self.features[st+z],w)>0)!=(flip==j))
                z=z*2+1+c
                path.append(c)
            return tuple(path)
        p=walk(None)
        _,rows,_,ok=self.describe(i,p)
        if ok:result.append(2);continue
        j=max(range(n),key=lambda k:dot(rows[k],r))
        result.append(int(self.describe(i,walk(j))[-1]))
    return [[int(np.count_nonzero(np.asarray(result)[d.tags==t]==2)),int(np.count_nonzero(np.asarray(result)[d.tags==t]))] for t in range(7)]

def brief(v):
    a=np.asarray(v)
    return [*map(int,a[:5].sum(0)),*map(int,a[5:].sum(0))]
def run():
    start=clock()
    d=Dev()
    engine=Geometry(d)
    candidates={'plain':('first_threeq_plain','far','first_threeq_plain','distance'),
     'near':('distance','first_threeq_plain','distance','first_threeq_plain'),
     'hybrid':('first_threeq_plain','inverse','first_threeq_plain','distance'),
     'smooth':('first_threeq_phase','smooth_threeq_plain','first_threeq_plain','inverse'),
     'next':('first_threeq_plain','damp_threeq_first','first_threeq_plain','inverse')}
    programs=[]
    for init in ['near','plain','hybrid','smooth','next']:
        for aug in ['rank','shared','plain']:programs.append((init,'mixed',.1,aug))
    programs += [('plain',mode,reg,'rank') for mode in ('mixed','binary','continuous') for reg in (.01,1.)]
    out=[]
    for init,mode,reg,aug in programs:
        z0,z1,s0,s1=candidates[init]
        engine.clear()
        u=unit(z0,names)
        v=unit(s0,engine.names)
        den=1
        base=engine.measure(u,v)
        results=[]
        for stage in (0,2,4):
            ids=np.flatnonzero(d.tags<=stage).tolist()
            for step in range(3):
                if step==0:
                    a=unit(z1,names)
                    b=unit(s1,engine.names)
                    meta={}
                else:
                    a,b,meta=engine.prop(ids,mode,reg,aug)
                u,v,den,r=engine.train(ids,u,a,v,b,den)
                scores=engine.measure(u,v)
                assert r['best']['loss']==2*len(ids)-int(np.sum(scores[:stage+1]))
                results.append(dict(stage=stage,step=step,propose=meta,w=a,r=b,result=r,scores=scores))
        print(init,mode,reg,aug,brief(base),'->',[brief(r['scores']) for r in results if r['step']==2],results[-1]['result']['n'],round(clock()-start,2),flush=True)
        out.append(dict(start=init,mode=mode,reg=reg,aug=aug,base=base,train=results))
    with (p/'learning.json').open('x') as fp:json.dump(out,fp)
if __name__=='__main__':run()
