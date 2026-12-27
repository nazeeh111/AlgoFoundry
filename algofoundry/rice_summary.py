"""Count, rank, merge and invert the minimal summaries of a Rice search.

A block length n and input bit width b are announced. The prefix length
is public. A state (l, (q_l, ..., q_h)) contains the quotient totals for
the shifts that can still matter. Joint mode answers (k, length). Index
mode answers k and chooses a canonical representative modulo translation.
"""
from itertools import accumulate
from typing import NamedTuple


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


class Band(NamedTuple):
    low:int
    sums:tuple

    @property
    def high(self):
        return self.low+len(self.sums)-1

    def at(self,k):
        if not self.low<=k<=self.high:
            raise ValueError("inactive shift")
        return self.sums[k-self.low]


def dimensions(n,b,t):
    check(all(type(q) is int for q in (n,b,t)) and 0<=t<=n and n and b>0,"dimensions")


def level(n,b,t,j):
    """Threshold below which the unseen suffix cannot flip this comparison.

    A negative threshold is equivalent to -1. Never construct a large
    power just to find out that the result will be negative.
    """
    if t==n:
        return n
    power=b-1-j
    return -1 if power>=n.bit_length() else max(-1,n-((n-t)<<power))


def normalize(n,t,state):
    """Give index-only states the lowest attainable additive offset."""
    lo,values=state
    steps=[2*y-x for x,y in zip(values,values[1:])]
    delta=min(values[-1],values[0]-(n+1-t if lo else 0),*(t+d for d in steps))
    check(delta>=0,"invalid translation")
    return Band(lo,tuple(x-delta for x in values))


def extract(n,b,prefix,*,joint):
    """Construct a state directly. This is the buffered reference."""
    t=len(prefix)
    dimensions(n,b,t)
    check(all(type(x) is int and 0<=x and x.bit_length()<=b for x in prefix),"source symbols")
    totals=[sum(x>>j for x in prefix) for j in range(b)]+[0]
    gap=[a-c for a,c in zip(totals,totals[1:])]
    lo=next(k for k,v in enumerate(gap) if v<=n)
    hi=next(k for k,v in enumerate(gap) if v<=level(n,b,t,k))
    state=Band(lo,tuple(totals[lo:hi+1]))
    return state if joint else normalize(n,t,state)


def merge(n,b,t,a,u,c,*,joint):
    """Use only states for the same announced n, b and output convention."""
    dimensions(n,b,t+u)
    check(0<=t and 0<=u,"prefix length")
    low=max(a.low,c.low)
    high=min(a.high,c.high)
    check(low<=high,"incompatible states")
    q=[a.at(i)+c.at(i) for i in range(low,high+1)]
    lo=hi=high
    for k in range(low,high):
        r=q[k-low]-q[k-low+1]
        if r<=n and lo==high:
            lo=k
        if r<=level(n,b,t+u,k):
            hi=k
            break
    state=Band(lo,tuple(q[lo-low:hi-low+1]))
    return state if joint else normalize(n,t+u,state)


def answer(n,complete,*,joint):
    check(complete.low==complete.high,"unfinished interval")
    k=complete.low
    return (k,n*(k+1)+complete.sums[0]) if joint else k


def realize(n,b,t,state):
    """Produce a prefix for a reachable joint or canonical index state."""
    dimensions(n,b,t)
    lo,values=state
    check(values and 0<=lo<=state.high<b,"empty interval")
    top=values[-1]
    counts=[0]*b
    if state.high==b-1:
        counts[-1]=top
    else:
        counts[state.high]=top%2
        counts[state.high+1]=top//2
    for j in range(lo,state.high):
        counts[j]=state.at(j)-2*state.at(j+1)
    if lo:
        counts[lo-1]=max(0,n+1-values[0])
    check(all(0<=x<=t for x in counts),"unrealizable column")
    xs=tuple(sum(1<<j for j,m in enumerate(counts) if i<m) for i in range(t))
    check(extract(n,b,xs,joint=True)==state,"invalid boundary")
    return xs


def next_range(n,b,t,j,q):
    """All possible Q[j-1] extending Q[j]=q inside the active interval."""
    return max(2*q,q+level(n,b,t,j-1)+1),min(2*q+t,q+n)


def cap(n,b,t,j):
    """Largest starting Q[j] with h=j. Negative means impossible."""
    return t if j==b-1 else 2*level(n,b,t,j)


def counts(n,b,t,*,table=None):
    """Both layer cardinalities in O(n*b) integer operations and O(n) cells.

    A pinned path has already used a zero top sum or a full column.
    Otherwise it needs a tight lower boundary to count in index mode.
    Pass a list for table to keep the completion counts for ranking.
    """
    dimensions(n,b,t)
    size=2*n+1
    joint=index=0
    free=need=None
    for j in range(b):
        if not j:
            free=[1]*size
            need=[0]*size
        else:
            all_prefix=list(accumulate(free,initial=0))
            tight_prefix=list(accumulate(need,initial=0))
            free=[0]*size
            need=[0]*size
            edge=n+1-t
            for q in range(size):
                a,d=next_range(n,b,t,j,q)
                no_constraint=int(q>=edge)
                pinned=int(q==edge)
                if a<=d:
                    no_constraint+=all_prefix[d+1]-all_prefix[a]
                    pinned+=tight_prefix[d+1]-tight_prefix[a]
                    if d==2*q+t:
                        pinned+=all_prefix[d+1]-all_prefix[d]-tight_prefix[d+1]+tight_prefix[d]
                free[q]=no_constraint
                need[q]=pinned
        highest=cap(n,b,t,j)
        if highest>=0:
            joint+=sum(free[:highest+1])
            index+=free[0]+sum(need[1:highest+1])
        if table is not None:
            table.append((need,free))
    return index,joint


class Codes:
    """Enumerative IDs. Retained IDs exclude public, input-independent tables."""

    def __init__(self,n,b,t,*,joint):
        self.n,self.b,self.t=n,b,t
        self.joint=joint
        self.table=[]
        self.width=counts(n,b,t,table=self.table)[int(joint)]
        self.bits=(self.width-1).bit_length()

    def options(self,j,q,pinned):
        n,b,t=self.n,self.b,self.t
        if q is None:
            for h in range(b):
                for v in range(cap(n,b,t,h)+1):
                    p=self.joint or v==0
                    yield h,v,p,self.table[h][p][v]
            return
        if (not j or q>=n+1-t) and (pinned or (j and q==n+1-t)):
            yield -1,0,True,1
        if j:
            a,d=next_range(n,b,t,j,q)
            for v in range(a,d+1):
                mark=pinned or v==2*q+t
                yield j-1,v,mark,self.table[j-1][mark][v]

    def rank(self,state):
        check(isinstance(state,Band) and state.sums and 0<=state.low<=state.high<self.b,
              "band dimensions")
        index=0
        j,q,pinned=None,None,None
        digits=[(h,state.at(h)) for h in range(state.high,state.low-1,-1)]+[(-1,0)]
        for k,value in digits:
            for h,v,p,size in self.options(j,q,pinned):
                if h==k and v==value:
                    check(size>0,"empty branch")
                    j,q,pinned=h,v,p
                    break
                index+=size
            else:
                raise ValueError("state outside code")
        check(0<=index<self.width,"state overflow")
        return index

    def unrank(self,index):
        check(type(index) is int and 0<=index<self.width,"state ID")
        digits=[]
        j=q=pinned=None
        while True:
            for h,v,p,size in self.options(j,q,pinned):
                if index>=size:
                    index-=size
                    continue
                if h<0:
                    return Band(j,tuple(reversed(digits)))
                digits.append(v)
                j,q,pinned=h,v,p
                break
            else:
                raise ValueError("unassigned ID")


def growth(n,t):
    """Coefficient of the eventual affine law in symbol width, t<n.

    P[q] counts expansions of q in powers of two with each digit in
    0..t. Split off the low digit, using an integer sliding sum.
    """
    dimensions(n,1,t)
    check(t<n,"completed blocks have separate output counts")
    prefix=[0,1]
    for q in range(1,n+1):
        # q = digit + 2*tail
        low=max(0,(q-t+1)//2)
        high=q//2
        prefix.append(prefix[-1]+prefix[high+1]-prefix[low])
    return sum(prefix[n-digit+1] for digit in range(t+1))-prefix[n-t+1]


def count_wide(n,b,t):
    """Exact even for an alphabet with a trillion bits per symbol."""
    dimensions(n,b,t)
    if t==n:
        return b,(2*b-1)*n+1
    base=2*n.bit_length()+1
    if b<=base:
        return counts(n,b,t)
    extra=(b-base)*growth(n,t)
    i,j=counts(n,base,t)
    return i+extra,j+extra


def profile(n,b):
    """Number of states per prefix length and peak persistent bits."""
    counts_by_layer=[count_wide(n,b,t) for t in range(n+1)]
    result={}
    for key,series in zip(("index","joint"),zip(*counts_by_layer),strict=True):
        # Emit directly at the last transition. A terminal ID need not
        # be stored between arrivals.
        width=max(series[:-1])
        result[key]=dict(width=width,bits=(width-1).bit_length(),
                         peaks=[t for t,w in enumerate(series[:-1]) if w==width],
                         terminal=series[-1],layers=list(series))
    return dict(samples=n,bits=b,**result)


def encode_state(n,b,values,*,joint):
    """Fold a stream by retaining only the enumerative ID after each update.

    Rebuilding the public tables at each step is intentionally slow. Code
    for the two adjacent layers can be shared across independent blocks.
    The returned index is charged for its full layer capacity.
    """
    t=0
    codes=Codes(n,b,t,joint=joint)
    index=0
    for x in values:
        head=codes.unrank(index)
        tail=extract(n,b,[x],joint=joint)
        state=merge(n,b,t,head,1,tail,joint=joint)
        t+=1
        codes=Codes(n,b,t,joint=joint)
        index=codes.rank(state)
    return index


if __name__=="__main__":
    from argparse import ArgumentParser
    import json
    p=ArgumentParser(description=__doc__)
    p.add_argument("samples",type=int)
    p.add_argument("bits",type=int)
    args=p.parse_args()
    print(json.dumps(profile(args.samples,args.bits),sort_keys=True))
