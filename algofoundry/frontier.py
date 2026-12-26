"""Two survivors per layer with learned integer ranking programs.

One score decides which subtrees to retain. A second score decides
which completed paths to test, in order. The interface never exposes
a price before a submission. The interpolation sweep needs no search
tree outside the nodes expanded by a policy on the specified grid.
"""
from dataclasses import dataclass,asdict
from itertools import product
from math import gcd
from typing import NamedTuple

from .adjacent_signals import FEATURES
from .trace_fit import Box,LIMIT,minimum
from .two_attempts import BASIC,FORECAST,dot,require


LABELS=tuple("forecast/"+x for x in BASIC+FORECAST)+tuple("observation/"+x for x in FEATURES)
DIM=len(LABELS)
SCALE=10**10
RESOLUTION=10**7


def encode(value):
    """Round a signed input to the seven-place sensor interface, clip at
    zero, then apply u/(1+u) in exact arithmetic with ties to even."""
    n=max(0,round(RESOLUTION*float(value)))
    d=RESOLUTION+n
    q,r=divmod(n*SCALE,d)
    return q+int(2*r>d or (2*r==d and q%2))


def path(i):
    """Node 1 is the root. 2i and 2i+1 append 0 and 1 respectively."""
    require(type(i) is int and i>0,"invalid node")
    return tuple(map(int,bin(i)[3:]))


class Outcome(NamedTuple):
    success: bool
    cost: int
    loss: float


class Tree:
    """Lazy adapter. Each distinct prefix and terminal price is charged once."""
    def __init__(self,task):
        require(not task.nodes and not task.log and not task.feedback,"nonempty history")
        self.task=task
        self.h=task.h
        self.rows={}
        self.log={}

    def observe(self,i):
        if i not in self.rows:
            step=self.task.split(path(i//2))
            for c in (0,1):
                self.rows[2*(i//2)+c]=tuple(map(encode,(*step.costs[c],*step.raw[c])))
        return self.rows[i]

    def price(self,i):
        if i not in self.log:
            item=self.task.submit(path(i))
            self.log[i]=Outcome(item.success,item.cost,float(item.loss))
        return self.log[i]


def norm(w):
    return sum(map(abs,w))


def reduce_score(v):
    scale=gcd(*v)
    require(scale>0,"zero score")
    return tuple(x//scale for x in v)


@dataclass(frozen=True,slots=True)
class Ranker:
    keep: tuple[int,...]
    finish: tuple[int,...]

    def __post_init__(self):
        for w in self.keep,self.finish:
            require(len(w)==DIM and all(type(t) is int for t in w) and norm(w)>0,
                    "invalid integer score")

    def export(self):
        return asdict(self)

    @classmethod
    def load(cls,row):
        require(set(row)=={"keep","finish"},"unexpected fields")
        return cls(tuple(row["keep"]),tuple(row["finish"]))

    @classmethod
    def axis(cls,k):
        w=tuple(int(x=="forecast/"+k) for x in LABELS)
        return cls(w,w)


INITIAL=Ranker.axis("next")


def combine(old,new,t,top):
    require(type(t) is int and type(top) is int and 0<=t<=top and top>=1,"invalid grid point")
    left,right=(top-t)*norm(new),t*norm(old)
    return reduce_score(tuple(left*a+right*b for a,b in zip(old,new,strict=True)))


def interpolate(old,new,x,y,top=LIMIT):
    return Ranker(combine(old.keep,new.keep,x,top),combine(old.finish,new.finish,y,top))


def children(parents):
    return tuple(2*i+c for i in parents for c in (0,1))


def candidates(tree,model,log=None):
    """Unordered retention, then an ordered pair at the last layer."""
    parents=(1,)
    for depth in range(1,tree.h+1):
        last=depth==tree.h
        moves=children(parents)
        w=model.finish if last else model.keep
        winners=tuple(sorted(moves,key=lambda i:(dot(w,tree.observe(i)),i))[:2])
        if log is not None:
            log.append((last,moves,winners))
        parents=tuple(sorted(winners))
    return winners


def propose(task,model):
    """Spend exactly 2h-1 expansions and at most two proposals."""
    tree=Tree(task)
    for i in candidates(tree,model):
        ok=tree.price(i).success
        yield task.log[path(i)]
        if ok:
            return


class Tile(NamedTuple):
    x0: int
    x1: int
    y0: int
    y1: int
    order: tuple[int,int]


def partition(tree,old,new,top=LIMIT):
    """Cover the whole update grid by rectangles with fixed proposals.

    At a layer, impose only the comparisons that place each retained
    node before each discarded node. At the final layer also impose
    the relative order of the two retained nodes. Keep the first
    breakpoint across the complete prefix trace, including ancestors.
    """
    require(type(top) is int and top>=1,"invalid grid limit")
    # A zero vector is disallowed in the saved model format. An odd
    # grid excludes the midpoint of two opposite unit directions.
    if top%2==0:
        interpolate(old,new,top//2,top//2,top)
    lines={}
    def cut(moves,last,t):
        a,b=(old.finish,new.finish) if last else (old.keep,new.keep)
        for i in moves:
            if i not in lines:
                v=tree.observe(i)
                origin=norm(b)*dot(a,v)
                lines[i]=(top*origin,norm(a)*dot(b,v)-origin)
        def key(i):
            c,d=lines[i]
            return c+d*t,i
        kept=tuple(sorted(moves,key=key)[:2])
        pairs=list(product(kept,[i for i in moves if i not in kept]))
        if last:
            pairs.append(kept)
        stop=top
        for i,j in pairs:
            u,v=lines[i]
            w,z=lines[j]
            if v>z:
                stop=min(stop,(w-u-int(i>j))//(v-z))
        require(t<=stop,"empty rank interval")
        return tuple(kept if last else sorted(kept)),stop

    x=0
    while x<=top:
        end=top
        parents=(1,)
        for _ in range(1,tree.h):
            parents,stop=cut(children(parents),False,x)
            end=min(end,stop)
        leaves=children(parents)
        y=0
        while y<=top:
            order,stop=cut(leaves,True,y)
            yield Tile(x,end,y,stop,order)
            y=stop+1
        x=end+1


def charge(tree,order):
    """Failure count with exact early termination."""
    first,second=order
    if tree.price(first).success:
        return 0
    return 1+int(not tree.price(second).success)


def fit(trees,old,new,top=LIMIT):
    """Exact line searches in two independent scores using one joint loss."""
    boxes=[]
    counts=[]
    coverage=[]
    for tree in trees:
        n=area=0
        for x,r,y,u,pair in partition(tree,old,new,top):
            n+=1
            area+=(r-x+1)*(u-y+1)
            cost=charge(tree,pair)
            if cost:
                boxes.append(Box(x,r,y,u,cost,0))
        require(area==(top+1)**2,"grid area")
        counts.append(n)
        coverage.append(len(tree.log))
    best=minimum(boxes,top)
    model=interpolate(old,new,best.x,best.y,top)
    return model,dict(loss=best.loss,count=best.count,x=best.x,y=best.y,
                      tiles=counts,priced=coverage)
