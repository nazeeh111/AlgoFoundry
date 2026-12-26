"""Retrospective compression of a two-attempt learning log.

Inference and independent verification do not require SciPy. This
optional search uses full reachable trials, a common subdivision,
a cutting-plane relaxation and restricted binary optimization.
Only a checked witness and a checked lower bound establish optimality.
"""
from fractions import Fraction
from itertools import combinations
from math import lcm
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csr_matrix, vstack

from .deletions import refits
from .influence import reach
from .trace_fit import encode,windows,winners
from .two_attempts import require


def outcomes(segment,task):
    """Exhaustive forward control with a partition labelled by its two paths."""
    Q=segment.top
    observed=reach(segment,task)
    items=[observed[p] for p in sorted(observed)]
    intervals=[windows(t,Q) for t in items]
    cells=[]
    for a,(record,(interval,_)) in enumerate(zip(items,intervals,strict=True)):
        if not interval:
            continue
        if record.success:
            cells.append((*interval,0,Q,a,-1))
            continue
        decisions=winners(record.repair,Q)
        for b,(_,possible) in enumerate(intervals):
            for j,u,v in possible:
                x=max(interval[0],u)
                y=min(interval[1],v)
                if x<=y and j in decisions:
                    cells.append((x,y,*decisions[j],a,b))
    size=sum((b-a+1)*(d-c+1) for a,b,c,d,_,_ in cells)
    require(size==(Q+1)**2,"partition area")
    return items,cells


def subdivision(observations):
    xs=sorted({v for _,rows in observations for a,b,*_ in rows for v in (a,b+1)})
    ys=sorted({v for _,rows in observations for _,_,a,b,_,_ in rows for v in (a,b+1)})
    xid={v:j for j,v in enumerate(xs)}
    yid={v:j for j,v in enumerate(ys)}
    experiments=[]
    regions=[]
    for i,(items,rows) in enumerate(observations):
        start=len(experiments)
        experiments.extend((i,v.path,not v.success) for v in items)
        for a,b,c,d,p,q in rows:
            loss=int(not items[p].success)+int(q>=0 and not items[q].success)
            regions.append((xid[a],xid[b+1],yid[c],yid[d+1],i,start+p,start+q if q>=0 else -1,loss))
    return xs,ys,experiments,np.asarray(regions,np.int64)


def compulsory(regions,shape,full,delta):
    """A point wins some fit iff its loss minus max(0,d_i-delta_i) equals full."""
    loss=np.zeros(shape,np.int32)
    offset=np.zeros_like(loss)
    for a,b,c,d,i,p,q,value in regions.tolist():
        loss[a:b,c:d]+=value
        if value>delta[i]:
            area=offset[a:b,c:d]
            np.maximum(area,value-delta[i],out=area)
    require(int(loss.min())==int((loss-offset).min())==full,"wrong omission floor")
    winning=loss-offset==full
    labels=set()
    for a,b,c,d,i,p,q,_ in regions.tolist():
        if winning[a:b,c:d].any():
            labels.update((p,q))
    labels.discard(-1)
    return labels,winning


class Compression:
    """Separate violated rival inequalities without building one giant LP."""
    def __init__(self,observations,top):
        self.x,self.y,self.labels,regions=subdivision(observations)
        self.shape=len(self.x)-1,len(self.y)-1
        results=refits([encode(t,top) for t,_ in observations],top,settled=True)
        self.full=results[0].loss
        self.delta=np.array([self.full-r.loss for r in results[1:]],np.int32)
        self.required,self.wins=compulsory(regions,self.shape,self.full,self.delta)
        self.options=[j for j,(_,_,fail) in enumerate(self.labels) if fail and j not in self.required]
        slot={key:j for j,key in enumerate(self.options)}
        self.n=len(slot)
        pairs={}
        units=np.zeros(len(regions),np.int32)
        vectors=[]
        # First failures have a single variable. A failed retry also
        # requires its first failure. Share a product in either order.
        for index,(*_,p,q,value) in enumerate(regions):
            cols=[]
            if value:
                if p in self.required:
                    units[index]+=1
                else:
                    cols.append(slot[p])
            if value==2:
                if p in self.required and q in self.required:
                    units[index]+=1
                elif p in self.required or q in self.required:
                    cols.append(slot[q if p in self.required else p])
                else:
                    key=tuple(sorted((slot[p],slot[q])))
                    cols.append(pairs.setdefault(key,self.n+len(pairs)))
            vectors.append(cols)
        self.fixed=units
        self.vectors=vectors
        self.a,self.b,self.c,self.d,self.task,_,_,_=regions.T
        self.charge=self.delta[self.task]
        self.parent=np.array(list(pairs),np.int64).reshape(-1,2)
        self.m=self.n+len(pairs)
        self.objective=np.r_[np.ones(self.n),np.zeros(len(pairs))]
        self.cost=self.matrix(vectors)
        repeat=2*len(pairs)
        columns=np.stack([self.parent.ravel(),np.repeat(list(pairs.values()),2)],axis=1)
        self.links=csr_matrix(([1.,-1.]*repeat,(np.repeat(np.arange(repeat),2),columns.ravel())),
                              shape=(repeat,self.m))
        self.cuts={}

    def matrix(self,rows):
        cols=[j for entries in rows for j in entries]
        indices=np.repeat(np.arange(len(rows)),list(map(len,rows)))
        return csr_matrix((np.ones(len(cols)),(indices,cols)),shape=(len(rows),self.m))

    def extend(self,x):
        v=np.asarray(x)[:self.n]
        return np.r_[v,np.minimum(v[self.parent[:,0]],v[self.parent[:,1]])]

    def gaps(self,x):
        """Positive values violate some fit. Saturate product bounds first."""
        values=self.cost@self.extend(x)+self.fixed
        n,m=self.shape
        grid=np.zeros((n+1,m+1),float)
        for a,s in ((self.a,1),(self.b,-1)):
            for b,t in ((self.c,1),(self.d,-1)):
                np.add.at(grid,(a,b),s*t*values)
        costs=grid.cumsum(axis=0).cumsum(axis=1)[:n,:m]
        field=self.full+1-costs
        extra=np.zeros_like(field)
        surcharge=values-self.charge
        for j in np.nonzero(surcharge>1e-8)[0]:
            region=extra[self.a[j]:self.b[j],self.c[j]:self.d[j]]
            np.maximum(region,surcharge[j],out=region)
        field+=extra
        # The compulsory trials have already fixed every winner.
        require(np.allclose(field[self.wins],1,rtol=0,atol=1e-7),"changed winner")
        field[self.wins]=-np.inf
        return field,surcharge

    def separate(self,x,count):
        field,surcharge=self.gaps(x)
        if field.max()<=1e-6:
            return 0
        # One most-violated point per spatial tile diversifies the cuts.
        nx,ny=32,24
        a,b=self.shape
        w,h=(a+nx-1)//nx,(b+ny-1)//ny
        padded=np.pad(field,((0,w*nx-a),(0,h*ny-b)),constant_values=-np.inf)
        tile=padded.reshape(w,nx,h,ny).max(axis=(1,3))
        candidates=[]
        for i,j in zip(*np.nonzero(tile>1e-6)):
            i,j=int(i*nx),int(j*ny)
            f=field[i:i+nx,j:j+ny]
            r,s=divmod(int(f.argmax()),f.shape[1])
            candidates.append((-f[r,s],i+r,j+s))
        added=0
        for _,u,v in sorted(candidates):
            mask=(self.a<=u)&(u<self.b)&(self.c<=v)&(v<self.d)
            rows=np.flatnonzero(mask)
            require(len(rows)==len(self.delta),"incomplete trial map")
            z=surcharge[rows]
            skip=-1 if z.max()<1e-7 else int(z.argmax())
            key=u,v,skip
            if key in self.cuts:
                continue
            rhs=self.full+1
            if skip>=0:
                rows=rows[self.task[rows]!=skip]
                rhs-=int(self.delta[skip])
            rhs-=int(self.fixed[rows].sum())
            require(rhs>0,"inactive cut")
            self.cuts[key]=([k for r in rows for k in self.vectors[r]],rhs)
            added+=1
            if added==count:
                break
        require(added,"no progress in separation")
        return added

    def system(self):
        cover,targets=zip(*self.cuts.values(),strict=True)
        A=vstack((self.links,self.matrix(cover)),format="csr")
        return A,np.r_[np.zeros(self.links.shape[0]),np.asarray(targets,float)]

    def relax(self,limit=80):
        history=[]
        self.separate(np.zeros(self.n),64)
        for n in range(limit):
            A,b=self.system()
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore",message="Unrecognized options detected.*")
                ans=linprog(self.objective,-A,-b,bounds=(0,1),method="highs",options={"threads":1})
            require(ans.success,ans.message)
            added=self.separate(ans.x,50 if n<10 else 80)
            history.append(dict(cuts=len(self.cuts)-added,added=added,value=round(ans.fun,9)))
            if not added:
                numbers=-ans.ineqlin.marginals[self.links.shape[0]:]
                values=[Fraction(float(v)).limit_denominator(10000) for v in numbers]
                price=lcm(*(z.denominator for z in values))
                rivals=[(self.x[x],self.y[y],i,int(v*price)) for (x,y,i),v in
                        zip(self.cuts,values,strict=True) if v>0]
                return ans.x[:self.n],price,rivals,history
        raise ValueError("relaxation iteration limit")

    def binary(self,x,keep):
        """Try a small set of columns. An unsuccessful search proves nothing."""
        A,b=self.system()
        lower=(x>1-1e-7).astype(float) if keep else np.zeros_like(x)
        upper=(x>1e-7).astype(float)
        fixed=self.extend(lower)
        indices=np.flatnonzero(self.extend(upper)>fixed)
        J=A[:,indices]
        rhs=b-A@fixed
        relevant=((np.arange(len(rhs))<self.links.shape[0])|(rhs>0))&(J.getnnz(axis=1)>0)
        require(not np.any(rhs[~relevant]>1e-8),"infeasible fixed assignments")
        if not len(indices):
            return lower
        # Keep the strongest copy of a repeated row after fixing variables.
        mat=J[relevant].tocsr()
        cut=rhs[relevant].astype(int)
        distinct={}
        for j in range(mat.shape[0]):
            key=slice(mat.indptr[j],mat.indptr[j+1])
            tag=(mat.indices[key].tobytes(),mat.data[key].tobytes())
            if tag not in distinct or cut[j]>cut[distinct[tag]]:
                distinct[tag]=j
        ids=np.array(list(distinct.values()),dtype=int)
        costs=self.objective[indices]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="Unrecognized options detected.*")
            ans=milp(costs,integrality=costs.astype(np.int32),bounds=Bounds(0.,1.),
                constraints=LinearConstraint(mat[ids],cut[ids],np.inf),
                options={"threads":1,"mip_rel_gap":0.0,"node_limit":10000})
        if ans.x is None:
            return None
        fixed[indices]=ans.x
        return np.rint(fixed[:self.n])

    def solve(self):
        if not self.options or self.gaps(np.zeros(self.n))[0].max()<=0:
            return self.required,1,[],dict(relaxation=[],binary=[])
        x,price,tests,trace=self.relax()
        target=int(np.ceil(x.sum()-1e-6))
        integers=[]
        for keep in (True,False):
            for _ in range(25):
                v=self.binary(x,keep)
                if v is None:
                    break
                further=self.separate(v,150)
                integers.append(dict(fixed=keep,optional=int(v.sum()),added=further))
                if not further:
                    if int(v.sum())==target:
                        selected=self.required|{self.options[j] for j in np.flatnonzero(v)}
                        return selected,price,tests,dict(relaxation=trace,binary=integers)
                    break
        raise ValueError("no matching certificate found")


def extra_successes(pairs,required,success,price):
    """Shrink lower-bound evidence one task at a time, by exact local search."""
    available=sorted({p for a,b,w in pairs for p in (a,b) if p in success and p not in required})
    def benefit(proved):
        rewards={}
        for a,b,w in pairs:
            if a in proved:
                continue
            for term in ((a,),) if b in proved else ((a,),(a,b)):
                k=frozenset(term)-required
                rewards[k]=rewards.get(k,0)+w
        vertices=set().union(*rewards)
        # Deleting a vertex with incident sum <= price, or selecting one
        # with singleton reward >= price, preserves a maximum.
        constant=rewards.pop(frozenset(),0)
        while vertices:
            keep={u for u in vertices if rewards.get(frozenset([u]),0)>=price}
            drop={u for u in vertices if sum(w for t,w in rewards.items() if u in t)<=price}-keep
            if not keep and not drop:
                break
            vertices-=keep|drop
            other={}
            for term,w in rewards.items():
                if term&drop:
                    continue
                t=term-keep
                other[t]=other.get(t,0)+w
            rewards=other
            constant+=rewards.pop(frozenset(),0)-price*len(keep)
        return constant+max(sum(w for t,w in rewards.items() if t.issubset(sub))-price*n
                    for n in range(len(vertices)+1) for sub in combinations(vertices,n))
    limit=benefit(success)
    for n in range(len(available)+1):
        for selected in combinations(available,n):
            if benefit((success&required)|set(selected))==limit:
                return selected
    raise ValueError("missing lower witness")
