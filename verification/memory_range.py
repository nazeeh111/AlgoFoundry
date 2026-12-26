"""Independently test the transfer interval over all smallest optimal tables.

Use obstruction intervals checked by read_memory.py. No C++ helpers.
A forward vector recurrence searches all suffixes. A reverse pass prunes
boundaries using the already exhibited empirical minima. Target costs
enter only as a second lexicographic coordinate.
"""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from bisect import bisect_right
import runpy
import numpy as np

base=runpy.run_path(str(Path(__file__).with_name("read_memory.py")))
m=base["m"]
read,check,raw,ALL,D=(m[k] for k in ("read","check","raw","ALL","D"))


class Forward:
    """Index live path counts in first-value order and purchased-subset order."""
    def __init__(self,train,test,first,weights=None):
        self.first=first
        self.size=1<<(D-1)
        if weights is None:
            weights=[1]*len(test)
        check(len(weights)==len(test) and all(type(w) is int and w>0 for w in weights),
              "positive test masses")
        self.scale=D*sum(weights)+1
        check((D*len(train)+1)*self.scale<1<<63,"packed score does not fit")
        others=sorted(ALL-{first})
        self.values=sorted({x[first] for x,h in train+test})
        self.distinct=sorted({x[first] for x,h in train})
        index={v:j+1 for j,v in enumerate(self.values)}
        self.source=self.prefix(train,index,others)
        self.target=self.prefix(test,index,others,weights)
        self.incoming=[]
        layer=[0]
        by_size=defaultdict(list)
        for s in range(1,self.size):
            by_size[s.bit_count()].append(s)
        for step in range(1,D):
            curr=by_size[step]
            columns={s:i for i,s in enumerate(layer)}
            idx=[[columns[s^(1<<i)] for i in range(D-1) if (1<<i)&s] for s in curr]
            self.incoming.append((np.array(curr),np.array(idx)))
            layer=curr

    def prefix(self,records,index,others,weights=None):
        # Each row starts unresolved on every subset. A successful
        # support deletes that row's cost from every superset.
        n=len(records)
        if weights is None:
            weights=[1]*n
        check(sum(weights)<=65535,"too much mass for this storage type")
        order=sorted(zip(records,weights,strict=True),key=lambda r:r[0][0][self.first])
        raw_table=np.ones((self.size,n),dtype=np.uint8)
        counts=np.zeros(len(self.values)+1,dtype=int)
        location={j:1<<k for k,j in enumerate(others)}
        location[self.first]=0
        for i,((x,hits),wt) in enumerate(order):
            counts[index[x[self.first]]]+=1
            for h in hits:
                raw_table[sum(location[j] for j in h),i]=0
        for i in range(D-1):
            tab=raw_table.reshape(-1,2,1<<i,n)
            tab[:,1]&=tab[:,0]
        check(raw_table[0].all(),"single scalar settled a record")
        raw_table[-1]=0  # no thirteenth purchase
        p=np.zeros((self.size,n+1),np.uint16)
        np.multiply(raw_table,np.asarray([u for _,u in order],dtype=np.uint16),out=p[:,1:])
        np.cumsum(p[:,1:],axis=1,dtype=np.uint16,out=p[:,1:])
        return p[:,np.cumsum(counts)].T.copy()

    def opt(self,w):
        # w[S] is the charge for the *next* measurement. Root acquisition
        # always costs one on every record. A second purchase is mandatory.
        w=w.astype(np.int64,copy=False)
        stage=2*w[:,0:1]
        for masks,prev in self.incoming:
            stage=stage[:,prev].min(axis=2)+w[:,masks]
        return stage[:,0]

    def price(self,l,r):
        a=self.source[r].astype(np.int64)-self.source[l]
        b=self.target[r]-self.target[l]
        low=self.opt(a*self.scale+b)
        high=self.opt(a*self.scale-b)
        t=low//self.scale
        check(np.array_equal(t,-((-high)//self.scale)),"lexicographic minima disagree")
        return t,low-t*self.scale,t*self.scale-high

    def suffix_start(self,left,right,end,bound):
        # Find the first possible beginning for an optimal last block.
        # Using training counts alone prevents target-dependent pruning.
        l,r=left-1,right+1
        while l+1<r:
            i=(l+r)//2
            value=self.opt(self.source[[end]]-self.source[[i]])[0]
            if value==bound[end]-bound[i]:
                r=i
            else:
                l=i
        check(r<=right,"unreachable block")
        return r

    def compute(self,program,train):
        bound=[0]*(len(self.values)+1)
        index={t:j+1 for j,t in enumerate(self.values)}
        for x,h in train:
            bound[index[x[self.first]]]+=base["price"](program["program"],x,h)
        bound=np.cumsum(bound)
        # Each extended interval has at least one forced gap by the
        # independent prefix search. Disjoint gap sets and a matching
        # program imply exactly one per set.
        domains=[[0,0]]
        for i,j in program["ranges"][:-1]:
            domains.append([index[self.distinct[i]],index[self.distinct[j]]-1])
        domains.append([len(self.values)]*2)
        for k in range(len(domains)-2,0,-1):
            lo,hi=domains[k]
            domains[k][0]=self.suffix_start(lo,hi,domains[k+1][0],bound)
        # A required cut must never occur earlier than the latest
        # backwards packing permits, by heredity of optimality.
        frontier={0:(0,0)}
        tested=0
        valid=0
        for lo,hi in domains[1:]:
            edge=[(l,r) for r in range(lo,hi+1) for l in frontier if l<r and bound[r]>bound[l]]
            nxt={}
            for idx in range(0,len(edge),128):
                batch=edge[idx:idx+128]
                l,r=np.asarray(batch).T
                t,x,y=self.price(l,r)
                tested+=len(batch)
                for pos,(a,b) in enumerate(batch):
                    if t[pos]!=bound[b]-bound[a]:
                        continue
                    valid+=1
                    old=nxt.get(b,(10**20,-1))
                    low,high=frontier[a]
                    nxt[b]=min(old[0],low+int(x[pos])),max(old[1],high+int(y[pos]))
            check(nxt,"no valid continuation")
            frontier=nxt
        return dict(range=list(frontier[len(self.values)]),grouped=len(self.values),
                    checked_edges=tested,allowed_edges=valid,layers=len(domains)-1)

    def fixed(self):
        # This routine is conditioned on the first read. Global
        # optimality of a first read must be checked separately.
        t,low,high=self.price([0],[-1])
        return int(t[0]),[int(low[0]),int(high[0])]

    def one(self,gaps,optimum):
        levels=set()
        for a,b in gaps:
            levels.update(range(bisect_right(self.values,a),bisect_right(self.values,b)+1))
        t=sorted(levels)
        left,right=self.price([0]*len(t),t),self.price(t,[-1]*len(t))
        check(all(left[0]+right[0]==optimum),"not a training minimizer")
        return dict(range=[int((left[1]+right[1]).min()),int((left[2]+right[2]).max())],
                    partitions=len(t))


def witness(w,d,train,test):
    check(w["first"]==d["first"] and len(w["cuts"])==d["minimum_cuts"],"changed table size")
    check(len(w["orders"])==len(w["cuts"])+1 and all(s[0]==w["first"] and
          sorted(s)==list(range(D)) for s in w["orders"]),"invalid priority list")
    check(all(type(z) is int for z in w["cuts"]) and w["cuts"]==sorted(set(w["cuts"])),"threshold order")
    def score(data):
        return sum(base["price"](w,x,h) for x,h in data)
    check(score(train)==d["second_lower"],"not an empirical minimum")
    return score(test)


def validate_gaps(rows,fit,reported):
    """Find every optimum gap again, before looking at target values."""
    fresh=m["optimal"](rows,fit)
    check(fresh==reported,"incomplete or altered one-comparison certificate")
    return fresh


def audit(location):
    repo=Path("results")
    data=m["bank"](repo)
    a=sum(read(repo/"unpriced-sequence.json"),[])
    b=read(repo/"unpriced/balanced.json")["inputs"]
    single=read(repo/"read-order-check.json")["verified"]
    out={}
    for key,side,other in (("stage-5",a,b),("balanced",b,a)):
        rows={tuple(x) for x in side}
        train=[data[tuple(j)] for j in side]
        test=[data[tuple(j)] for j in other if tuple(j) not in rows]
        check(len(train)==2160 and len(test)==1815,"sample sizes")
        w=read(repo/"read-memory"/(key+".json"))
        optimum=validate_gaps(train,read(repo/"read-order"/(key+".json")),single[key])
        lower=base["certify"](train,w)
        r=read(location/(key+".json"))
        check((r["minimum"],r["cuts"])==(lower["minimum"],lower["forced"]),"unverified objective")
        evaluator=Forward(train,test,w["first"])
        result=evaluator.compute(w,train)
        for i,name in enumerate(("best","worst")):
            value=witness(r[name]["program"],w,train,test)
            check(result["range"][i]==r[name]["cost"]==value,"different extreme")
        result["one"]=evaluator.one(optimum["optimal_gaps"],optimum["adaptive"])
        out[key]=result
        print(key,result,flush=True)
        del evaluator
    return out


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--location",type=Path,default=Path("results/memory-range"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=audit(args.location)
    with args.out.open("xb") as output:
        output.write(raw(result))
