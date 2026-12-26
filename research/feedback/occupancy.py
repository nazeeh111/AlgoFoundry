from dev import Dev,tags,p,clock,np,json
from scipy.optimize import minimize
class Wins:
    def __init__(self,data,ix):
        # Flatten the successful-path tree, sharing internal rows.
        paths=[]
        owner=[]
        leaf=[]
        signs=[]
        opened=[]
        for j in np.flatnonzero(ix & data.solvable):
            length=data.size[j]-1
            count=0
            for h in np.flatnonzero(data.good[j]):
                num=0
                for k in range(length):
                    b=(h>>(length-k-1))&1
                    paths.append(data.start[j]+num)
                    signs.append(1 if b else -1)
                    leaf.append(len(owner))
                    num=2*num+1+b
                count+=1
                owner.append(len(opened))
            opened.append(count)
        self.paths, self.use=np.unique(paths,return_inverse=True)
        self.owner=np.asarray(owner)
        self.start=np.cumsum([0]+opened[:-1])
        self.sign=np.asarray(signs,dtype=float)
        self.leaf=np.asarray(leaf)
        self.X=None
    def fit(self,fields,penalty,kind):
        X=self.X=fields[self.paths]
        def value(w):
            z=(X@w)[self.use]*self.sign
            l=np.bincount(self.leaf,weights=-np.logaddexp(0.,-z))
            if kind=='log':
                mx=np.maximum.reduceat(l,self.start)
                v=np.exp(l-mx[self.owner])
                a=np.add.reduceat(v,self.start)
                y=-np.sum(np.log(a)+mx)
                sensitivity=v/a[self.owner]
            elif kind=='hit':
                sensitivity=np.exp(l)
                y=-sensitivity.sum()
            elif kind=='uniform':
                sensitivity=np.ones_like(l)/np.bincount(self.owner)[self.owner]
                y=-l@sensitivity
            b=-self.sign/(1.+np.exp(np.clip(z,-500,500)))*sensitivity[self.leaf]
            g=X.T@np.bincount(self.use,weights=b)
            return y+.5*penalty*(w@w), g+penalty*w
        start=np.zeros(X.shape[1])
        test=np.arange(1,len(start)+1)/len(start)*.017
        l1,g=value(test)
        h=1e-5
        approx=(value(test*(1+h))[0]-value(test*(1-h))[0])/(2*h)
        assert np.isclose(g@test,approx,atol=1e-7)
        rr=minimize(value,start,method='L-BFGS-B',jac=True,options={'maxiter':55,'ftol':1e-10})
        return rr.x,rr.nit,rr.fun
def run():
    data=Dev()
    t=clock()
    win=Wins(data,~data.test)
    print('valid-only',len(win.paths),len(win.owner),flush=True)
    results={}
    for form,key in [('log','legacy'),('log','all'),('raw','legacy'),('rel','all'),('rel','legacy'),('log','cheap'),('signed','cheap'),('unit','cheap')]:
        X=data.fields(form,data.cuts()[key])
        for split in ['flat','remaining'] if form!='raw' else ['flat']:
            a=X if split=='flat' else np.concatenate((X,X*(data.h>3)[:,None]),axis=1)
            for mode in ['uniform','log','hit']:
                r=[]
                for pen in ([.01,.1,1.] if mode!='uniform' else [.1]):
                    w,steps,loss=win.fit(a,pen,mode)
                    score=data.report(a@w)
                    results[f'{form}-{key}-{split}-{mode}-{pen}']=dict(scores=score,cost=loss,steps=steps)
                    r.append([sum(score[:5]),*score[-2:]])
                print(form,key,split,mode,r,round(clock()-t,2),flush=True)
    with (p/'occ.json').open('x') as f:json.dump(results,f)
if __name__=="__main__":run()
