"""Learn a program to acquire sufficient evidence one scalar at a time.

The plan may compare any scalar already bought, at any point in its
unconditional prefix, and take either of two complete suffixes. The
learner optimizes the split, both orders and the location of the test.
No supplied final prices or attempt labels are required.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np

from .convex import require
from .dispatch import COUNT,schema


def bit_indices(mask):
    while mask:
        yield (mask&-mask).bit_length()-1
        mask&=mask-1


@dataclass(frozen=True)
class Plan:
    prefix:tuple
    test:int|None
    cut:int|None
    low:tuple
    high:tuple

    def __post_init__(self):
        for tail in (self.low,self.high):
            order=self.prefix+tail
            require(all(type(k) is int for k in order) and sorted(order)==list(range(len(order))),
                    "order must be a permutation")
        require(self.prefix and len(self.low)==len(self.high),"invalid plan")
        if self.test is None:
            require(self.cut is None and not self.low,"invalid fixed plan")
        else:
            require(type(self.test) is type(self.cut) is int and self.test in self.prefix and self.low,
                    "test must be on a purchased value")

    def export(self):
        return dict(prefix=list(self.prefix),test=self.test,cut=self.cut,low=list(self.low),high=list(self.high))

    @classmethod
    def load(cls,d):
        require(set(d)=={"prefix","test","cut","low","high"},"plan format")
        return cls(tuple(d["prefix"]),d["test"],d["cut"],tuple(d["low"]),tuple(d["high"]))

    def order(self,x):
        if self.test is None:
            return self.prefix
        return self.prefix+(self.low if x[self.test]<=self.cut else self.high)

    def infer(self,read,cuts):
        """Every visited prefix tests just the proofs it newly enables."""
        require(len(self.prefix)+len(self.low)==COUNT,"wrong input count")
        paid=checks=0
        data={}
        active=0
        def next_read():
            yield from self.prefix
            if self.low:
                yield from (self.low if data[self.test]<=self.cut else self.high)
        for i in next_read():
            data[i]=read(i)
            paid+=1
            group=activation(active,i)
            active|=1<<i
            for j in group:
                _,terms,sign=schema()[j]
                checks+=1
                if sum(w*data[k] for k,w in terms)<=cuts[j]:
                    return sign<0,paid,checks
        return None,paid,checks


@lru_cache(maxsize=None)
def activation(bought,i):
    extended=bought|(1<<i)
    return tuple(k for k,(m,_,_) in enumerate(schema()) if m&extended==m and m&bought!=m)


def proofs(x,cuts):
    return tuple(sorted({m for (m,terms,_),b in zip(schema(),cuts,strict=True)
                         if sum(w*x[i] for i,w in terms)<=b}))


def unresolved(sets,d):
    """For each subset S, report all examples without a usable proof on S."""
    require(0<d<=16 and sets,"empty training problem or unsupported width")
    active=np.ones((1<<d,len(sets)),dtype=np.uint8)
    for j,s in enumerate(sets):
        for mask in s:
            require(type(mask) is int and 0<mask<1<<d,"invalid support")
            active[mask,j]=0
    # A proof valid on one subset remains valid on every superset.
    for i in range(d):
        blocks=active.reshape((-1,2,1<<i,len(sets)))
        blocks[:,1]&=blocks[:,0]
    return active


def charge(plan,x,hits):
    mask=0
    for k,i in enumerate(plan.order(x),1):
        mask|=1<<i
        if any(mask&h==h for h in hits):
            break
    return k


def prefix_costs(totals):
    """Minimal arrival costs on every subset, stopping at the first proof."""
    distances=[(0,())]
    for mask in range(1,len(totals)):
        def through(i):
            prev=mask^(1<<i)
            value,path=distances[prev]
            return value+int(totals[prev]),(*path,i)
        distances.append(min(map(through,bit_indices(mask))))
    return distances


def conditional(v,i,pending,totals,prefix):
    """Solve all thresholds of feature i together. Prefix can delay the test."""
    order=np.argsort(v,kind="stable")
    split=np.flatnonzero(v[order[:-1]]!=v[order[1:]])
    if not len(split):
        return None,0
    full=len(totals)-1
    size=len(split)
    mass=int(totals[0])
    require(0<=mass*full.bit_length()<1<<63,"cost does not fit in signed 64 bits")
    dtype=np.uint16 if mass*full.bit_length()<=65535 else np.int64
    # Store only states with i already acquired. The coordinate mapping
    # deletes that bit. The first half of a row is the left subtree.
    work=np.empty(((full+1)//2,2*size),dtype=dtype)
    lowbits=(1<<i)-1
    def encode(m):
        return (m&lowbits)|((m>>(i+1))<<i)
    work[-1]=0
    best=None
    for code in range(len(work)-2,-1,-1):
        mask=(code&lowbits)|((code&~lowbits)<<1)|(1<<i)
        opt=work[code]
        steps=iter(bit_indices(full^mask))
        opt[:]=work[encode(mask|(1<<next(steps)))]
        for k in steps:
            np.minimum(opt,work[encode(mask|(1<<k))],out=opt)
        left=pending[mask,order].cumsum(dtype=dtype)[split]
        opt[:size]+=left
        opt[size:]+=int(totals[mask])-left
        rest=opt[:size]+opt[size:]
        loc=int(rest.argmin())
        arrival,sequence=prefix[mask]
        candidate=(arrival+int(rest[loc]),len(sequence),sequence,i,loc,mask)
        if best is None or candidate<best:
            best=candidate
    if best is None:
        return None,size
    cost,_,path,_,pos,mask=best
    def suffix(loc):
        now=mask
        answer=[]
        while now<full:
            _,k=min((int(work[encode(now|(1<<k)),loc]),k) for k in bit_indices(full^now))
            answer.append(k)
            now|=1<<k
        return tuple(answer)
    z=int(split[pos])
    threshold=(int(v[order[z]])+int(v[order[z+1]]))//2
    return (cost,Plan(path,i,threshold,suffix(pos),suffix(size+pos))),size


def teach(examples):
    """Exact empirical fit over all full read orders with at most one test."""
    require(examples,"no samples")
    values,proofs=zip(*examples)
    d=len(values[0])
    require(all(len(x)==d and all(type(v) is int for v in x) for x in values),"non-integral inputs")
    pending=unresolved(proofs,d)
    totals=pending.sum(axis=1)
    prefix=prefix_costs(totals)
    rate,path=prefix[-1]
    straight=Plan(path,None,None,(),())
    winning=straight
    order=(rate,0)
    info=[]
    for i in range(d):
        result,levels=conditional(np.asarray([x[i] for x in values],dtype=object),i,pending,totals,prefix)
        info.append([i,levels,result[0] if result else None])
        if result:
            v,plan=result
            rank=(v,len(plan.prefix),plan.prefix,i)
            if rank<order:
                order,winning=rank,plan
    for score,w in ((rate,straight),(order[0],winning)):
        require(sum(charge(w,x,tests) for x,tests in examples)==score,"Bellman reconstruction")
    return dict(samples=len(examples),static=straight.export(),adaptive=winning.export(),
                reads=[rate,order[0]],queries=int(totals[-1]),by_test=info)
