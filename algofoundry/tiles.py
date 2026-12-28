"""Index downward-closed sets with mixed-radix tiles.

The layout bills the full rectangular remainder block of each occupied
coarse cell. Boundary padding is intentional. A program consists of a
choice of chart and a target position, optionally gated by one feature.
No verdict for any proposed tile is needed to construct the two charts.
"""
from dataclasses import dataclass
from math import prod,isqrt

UNIT=32768
FAMILIES=("line","ball","rotor","cross")


def require(ok,why):
    if not ok:
        raise ValueError(why)


@dataclass(frozen=True)
class Region:
    kind:str
    n:int
    weights:tuple[int,...]

    def __post_init__(self):
        require(self.kind in FAMILIES and type(self.n) is int and self.n>1,"region")
        require(1<=len(self.weights)<=12 and all(type(w) is int and 0<w<self.n
                for w in self.weights),"weights")

    def extent(self,w):
        if self.kind=="line":
            return self.n//w
        if self.kind=="ball":
            return isqrt(self.n//w)
        if self.kind=="rotor":
            return (isqrt(1+8*(self.n//w))-1)//2
        return (self.n-1)//w

    def axis(self,w,k):
        if self.kind=="line":
            return w*k
        if self.kind=="ball":
            return w*k*k
        if self.kind=="rotor":
            return w*k*(k+1)//2
        return 1+w*k

    def value(self,x):
        terms=(self.axis(w,v) for w,v in zip(self.weights,x,strict=True))
        return prod(terms) if self.kind=="cross" else sum(terms)

    def sizes(self,steps):
        """Counts within every radius through n, with the given coarse spacings."""
        multiplicative=self.kind=="cross"
        n=self.n
        row=[1]*(n+1)
        if multiplicative:
            row[0]=0
        for w,k in zip(self.weights,steps,strict=True):
            require(type(k) is int and k>0,"step")
            nxt=row.copy()
            for j in range(k,self.extent(w)+1,k):
                value=self.axis(w,j)
                if multiplicative:
                    for u in range(value,n+1):
                        nxt[u]+=row[u//value]
                else:
                    for u in range(value,n+1):
                        nxt[u]+=row[u-value]
            row=nxt
        return row

    def path(self,capacity,chart):
        """Two deterministic paths ordered by the first or next excluded index."""
        require(chart in (0,1),"chart")
        w=self.weights
        r=[1]*len(w)
        while prod(r)<=capacity:
            yield tuple(r)
            choices=[i for i,x in enumerate(w) if r[i]<=self.extent(x)]
            if not choices:
                return
            j=min(choices,key=lambda i:(self.axis(w[i],r[i]+chart),i if chart else -i))
            r[j]+=1

    def schedule(self,extra):
        """Create the public inputs from the region and its unblocked size."""
        require(type(extra) is int and extra in (0,1),"headroom")
        d=len(self.weights)
        size=self.sizes([1]*d)[-1]
        capacity=1<<((size-1).bit_length()+extra)
        levels=[self.extent(w) for w in self.weights]
        ids={}
        charts=[]
        targets=[]
        for chart,c in enumerate((1,d)):
            menu=list(self.path(capacity,chart))
            require(len(menu)>=2,"insufficient actions")
            initial=prod(h+c for h in levels)
            x=[]
            for r in menu:
                wide=prod(h+c*k for h,k in zip(levels,r,strict=True))
                position=(wide-initial)*size*UNIT//(initial*max(capacity-size,1))
                x.append(position)
            def identify(i):
                return ids.setdefault(menu[i],len(ids))
            ranges=[[stop,identify(i),identify(j)] for stop,i,j in nearest_two(x)]
            charts.append(ranges)
            targets.append(dict(radices=[list(r) for r in menu],positions=x))
        features=dict(smallest=min(self.weights),largest=max(self.weights),
                      spread=capacity*10000//size,mean=100*sum(self.weights)//d)
        return dict(unit=UNIT,features=features,ranges=charts,programs=[list(r) for r in ids],
                    size=size,capacity=capacity,targets=targets)

    def calibrate(self,public):
        """Hidden evaluator. Cover both complete paths and *all* dyadic tiles.

        An extension by a power of two coarsens a grid. Its padded slot
        count cannot decrease. Pruning occurs only on such extensions.
        """
        d=len(self.weights)
        capacity=public["capacity"]
        prices={}
        def charge(r):
            if r not in prices:
                prices[r]=self.sizes(r)[-1]
            return prices[r]
        spans=[self.extent(w) for w in self.weights]
        def powers(r,initial):
            h=charge(r)
            if h*prod(r)>capacity:
                return
            yield h,r
            # Nondecreasing sequence of doubled coordinates, no duplicates.
            for j in range(initial,d):
                if r[j]<=spans[j]:
                    q=r[:j]+(2*r[j],)+r[j+1:]
                    yield from powers(q,j)
        dyadic,base=min(powers((1,)*d,0))
        candidates={tuple(r) for spec in public["targets"] for r in spec["radices"]}
        trial=min((charge(r),r) for r in candidates if charge(r)*prod(r)<=capacity)
        best=min(dyadic,trial[0])
        fees=[charge(tuple(r)) for r in public["programs"]]
        reject=[h*prod(r)>capacity or 8*h>9*best
                for r,h in zip(public["programs"],fees,strict=True)]
        return dict(entries=fees,failed=reject,best=best,dyadic=dyadic,power=list(base),
                    path=trial[0],witness=list(trial[1]),counts=len(prices))


def nearest_two(positions,unit=UNIT):
    """Maximal inclusive intervals for the two closest positions to 2*t.

    The squared distance differs from an affine function of the tick by
    the same quadratic for every proposal. Equal distances prefer early
    path indices. Crossing bounds impose exactly that strictness.
    """
    require(type(unit) is int and unit>0 and len(positions)>=2,"chart")
    start=0
    while start<=2*unit:
        value=[x*(x-4*start) for x in positions]
        order=sorted(range(len(value)),key=value.__getitem__)
        first,second=order[:2]
        stop=2*unit
        for rank,j in enumerate(order[1:]):
            i=second if rank else first
            rate=4*(positions[j]-positions[i])
            if rate>0:
                gap=value[j]-value[i]-int(j<i)
                stop=min(stop,start+gap//rate)
        require(stop>=start,"invalid crossing")
        yield stop,first,second
        start=stop+1
