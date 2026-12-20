"""One coordinate decision per visited section of a rational noise polytope."""
from dataclasses import dataclass
from math import floor,sqrt
from .bit_budget import cut,center
from .signal import materialize,check_signal
from .scan import check


@dataclass(frozen=True)
class Axis:
    index:int
    a:int
    b:int
    low:float
    high:float

    @property
    def width(self):
        return self.b-self.a+1

    @property
    def span(self):
        return self.high-self.low

    @property
    def edge(self):
        return min(-self.low,self.high-self.width+1)


def options(points,free,gain,counters=None):
    available=[]
    for j in free:
        if counters is not None:
            counters['projections']+=len(points)
        # Exact extrema decide feasibility. Relative floats parameterize a
        # policy only. The latter have no effect on the soundness of a cut.
        va=vb=None
        for row,_,_ in points:
            x=row[j+1]
            m=row[0]
            if va is None or x*da<va*m:
                va,da=x,m
            if vb is None or x*db>vb*m:
                vb,db=x,m
        a=-((-va*gain)//da)
        b=(vb*gain)//db
        if b<a:
            return ()
        low=-(a*da-va*gain)/da
        high=(vb*gain-a*db)/db
        # Store fractional residuals relative to the first integer for
        # numerical features. Add the integer part only when needed.
        available.append(Axis(j,a,b,low,high))
    return tuple(available)


def statistics(points,axis,gain):
    j,a=axis.index,axis.a
    values=[(v[j+1]*gain-a*v[0])/v[0] for v,_,_ in points]
    mean=sum(values)/len(values)
    spread=sum((x-mean)**2 for x in values)/len(values)
    return mean,sqrt(spread)


def closest(points,axis,gain,value):
    low,high=axis.a,axis.b
    v=min(high-low,max(0,floor(value+.5)))+low
    yield v
    step=1 if value>=v-low else -1
    for t in range(1,max(v-low,high-v)+1):
        if low<=v+t*step<=high:
            yield v+t*step
        if low<=v-t*step<=high:
            yield v-t*step


def choose(name,points,axes,gain):
    if name=="mrv":
        return min(axes,key=lambda x:x.width)
    if name=="span":
        return min(axes,key=lambda x:x.span)
    if name=="mrv-span":
        return min(axes,key=lambda x:(x.width,x.span))
    if name=="first":
        return axes[0]
    if name=="corner":
        return min(axes,key=lambda x:(x.width,min(-x.low,x.high-x.width+1)))
    if name=="spread":
        return min(axes,key=lambda x:statistics(points,x,gain)[1])
    if name=="mrv-spread":
        return min(axes,key=lambda x:(x.width,statistics(points,x,gain)[1]))
    if name=="tail":
        def score(x):
            mean,std=statistics(points,x,gain)
            return x.width,-abs(mean-round(mean))/max(std,1.e-15)
        return min(axes,key=score)
    if callable(name):
        return name(points,axes,gain)
    raise ValueError("rule missing")


def meter():
    return dict(visited=0,comparisons=0,sections=0,pairs=0,blends=0,largest=0,
                decisions=0,terminal=0,dead=0,projections=0)


class Run:
    def __init__(self,geo,actor,value_mode="midpoint",chart="center",record=False,limit=None):
        self.geo=geo
        self.spec=geo.spec
        self.chart=chart
        self.actor=actor
        self.value_mode=value_mode
        self.record=record
        self.limit=limit
        self.history=[]
        self.totals=meter()

    def ordered(self,points,x,gain):
        if self.value_mode=="midpoint":
            return center(x.a,x.b)
        if self.value_mode=="average":
            return closest(points,x,gain,statistics(points,x,gain)[0])
        if self.value_mode=="middle":
            return closest(points,x,gain,(x.low+x.high)/2.)
        raise ValueError("unknown test order")

    def descend(self,points,free,gain,assignment,actions=None):
        m=self.totals
        spec=self.spec
        m["visited"]+=1
        if self.limit is not None and (m["pairs"]>self.limit or m["visited"]>self.limit):
            raise OverflowError("pilot work limit")
        axes=options(points,free,gain,m) if actions is None else actions
        if not axes:
            m["dead"]+=1
            return None
        if len(axes)>1:
            m["decisions"]+=1
            m["comparisons"]+=len(axes)
            x=choose(self.actor,points,axes,gain)
            check(x in axes,"illegal learned axis")
        else:
            x=axes[0]
        if self.record:
            self.history.append([gain,len(points),list(free),x.index,x.a,x.b])
        return self.follow(points,free,gain,assignment,x)

    def follow(self,points,free,gain,assignment,x):
        m=self.totals
        spec=self.spec
        rest=tuple(j for j in free if j!=x.index)
        for t in self.ordered(points,x,gain):
            nxt=list(assignment)
            nxt[x.index]=t
            if not rest:
                m["terminal"]+=1
                row=materialize(spec,self.chart,nxt,gain)
                check_signal(spec,row,gain,self.geo.limit)
                return dict(bits=gain.bit_length()-1,x=row,coordinates=nxt)
            part=cut(points,spec.n,spec.k,spec.size-len(free),gain,x.index,t,m)
            answer=self.descend(part,rest,gain,nxt)
            if answer is not None:
                return answer
        return None

    def solve(self,max_bits=80):
        s=self.spec.size
        for a in range(max_bits+1):
            row=self.descend(self.geo.points,tuple(range(s)),1<<a,[0]*s)
            if row is not None:
                return dict(result=row,work=self.totals,trace=self.history)
        raise OverflowError("bit budget exhausted")
