"""State cost when zero symbols must leave the stored ID unchanged.

The block size n is public. The time of a fixed refresh is public, if
one is allowed. On the last sample emit directly. There is no hidden
counter in the sparse implementation. The states include all information
that depends on the prefix, including the first layer of each class.
"""
from bisect import bisect_right
from itertools import accumulate
from .rice_summary import Band,Codes,cap,check,counts,dimensions,extract,realize


class NewCodes(Codes):
    """Index only joint classes having no predecessor under zero extension."""
    def __init__(self,n,b,t):
        super().__init__(n,b,t,joint=True)
        check(0<t<n,"interior layer expected")
        self.width=sum(size for _,_,_,size in self.options(None,None,None))
        self.bits=(self.width-1).bit_length()

    def options(self,j,q,pinned):
        if q is not None:
            yield from super().options(j,q,pinned)
            return
        for h in range(self.b):
            for v in range(cap(self.n,self.b,self.t,h)+1):
                # Otherwise the first full interior column or a tight
                # bottom inequality must force the prefix length t.
                p=h==self.b-1 and v==self.t
                yield h,v,p,self.table[h][p][v]


def fresh(n,b,t,state):
    """Does this joint state need all t slots to realize?"""
    lo,v=state
    return (t==0 or (state.high==b-1 and v[-1]==t) or
            (lo>0 and v[0]==n+1-t) or
            any(x-2*y==t for x,y in zip(v,v[1:])))


def layers(n,b):
    dimensions(n,b,0)
    full=[1]
    added=[1]
    for t in range(1,n):
        table=[]
        _,joint=counts(n,b,t,table=table)
        full.append(joint)
        added.append(sum(table[h][h==b-1 and x==t][x]
                         for h in range(b) for x in range(cap(n,b,t,h)+1)))
    return full,added


def plan(n,b):
    """Optimal phase count and all one-refresh positions at the optimal bit cap."""
    full,new=layers(n,b)
    totals=list(accumulate(new))
    bits=(max(full)-1).bit_length()
    bound=1<<bits
    def size(a,z):
        return full[a]+totals[z]-totals[a]
    first=0
    starts=[]
    while first<n:
        starts.append(first)
        last=bisect_right(totals,bound-full[first]+totals[first])-1
        check(last>=first,"no available phase")
        first=last+1
    splits=[max(totals[a-1],size(a,n-1)) for a in range(1,n)]
    return dict(n=n,b=b,widths=full,new=new,unrefreshed=totals[-1],bits=bits,cap=bound,
                sparse_bits=(totals[-1]-1).bit_length(),greedy=starts,one_reset=splits,
                feasible=[a for a,z in enumerate(splits,1) if z<=bound])


class Sparse:
    """A constructive exact-size compiler for any one phase [a,end].

    The transition takes just the ID and an input value. Table construction
    and transition speed are deliberately separate from retained state.
    """
    def __init__(self,n,b,a=0,end=None):
        end=n-1 if end is None else end
        dimensions(n,b,a)
        check(a<=end<n,"phase bounds")
        self.n,self.b,self.a,self.end=n,b,a,end
        # A lazy book cache leaks which layers have occurred even after
        # different streams reach the same ID. Materialize the whole
        # public description once, in a fixed order independent of inputs.
        self.books=(Codes(n,b,a,joint=True),)+tuple(NewCodes(n,b,t) for t in range(a+1,end+1))
        self.offsets=tuple(accumulate((q.width for q in self.books),initial=0))
        self.width=self.offsets[-1]
        self.bits=(self.width-1).bit_length()

    def encode(self,t,band):
        check(self.a<=t<=self.end,"outside phase")
        while t>self.a and not fresh(self.n,self.b,t,band):
            values=realize(self.n,self.b,t,band)
            check(values[-1]==0,"a zero was expected in this class")
            t-=1
            band=extract(self.n,self.b,values[:-1],joint=True)
        return self.offsets[t-self.a]+self.books[t-self.a].rank(band)

    def prefix(self,identifier):
        check(type(identifier) is int and 0<=identifier<self.width,"invalid ID")
        k=bisect_right(self.offsets,identifier)-1
        t=self.a+k
        band=self.books[k].unrank(identifier-self.offsets[k])
        return realize(self.n,self.b,t,band)

    def start(self,values=()):
        check(len(values)==self.a,"wrong starting position")
        return self.encode(self.a,extract(self.n,self.b,values,joint=True))

    def advance(self,identifier,x):
        if x==0:
            return identifier
        values=self.prefix(identifier)+(x,)
        return self.encode(len(values),extract(self.n,self.b,values,joint=True))

    def refresh(self,previous,identifier,x):
        check(self.a==previous.end+1 and (self.n,self.b)==(previous.n,previous.b),
              "scheduled switch required")
        values=previous.prefix(identifier)+(x,)
        return self.start(values+(0,)*(self.a-len(values)))

    def finish(self,identifier,x):
        check(self.end==self.n-1,"last phase required")
        values=self.prefix(identifier)+(x,)
        band=extract(self.n,self.b,values,joint=True)
        k=band.low
        return k,self.n*(k+1)+band.sums[0]


if __name__=="__main__":
    from argparse import ArgumentParser
    import json
    p=ArgumentParser(description=__doc__)
    p.add_argument("samples",type=int)
    p.add_argument("bits",type=int)
    a=p.parse_args()
    print(json.dumps(plan(a.samples,a.bits),sort_keys=True))
