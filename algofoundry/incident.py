"""Share the exact incident intervals between bit estimation and generation."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import factorial,gcd,lcm
import numpy as np

from .adjacent import chain
from .adjacent_signals import Sensors
from .rounding import Frame
from .two_attempts import Task, require


def determinant(rows):
    """Absolute determinant by fraction-free elimination."""
    a = [list(row) for row in rows]
    n = len(a)
    previous = 1
    for k in range(n-1):
        j = next(j for j in range(k,n) if a[j][k])
        a[k],a[j] = a[j],a[k]
        pivot = a[k][k]
        for i in range(k+1,n):
            for j in range(k+1,n):
                a[i][j] = (a[i][j]*pivot-a[i][k]*a[k][j])//previous
        previous = pivot
    return abs(a[-1][-1])


def end(slope,terms,budget):
    """Positive root of slope*t + sum w*(v*t-a)_+ = budget.

    Starting from a lower supporting line gives an upper bound on the
    root. Drop breakpoints outside that upper bound, recompute and repeat.
    Each step after the first removes a breakpoint or terminates.
    """
    require(slope>=0 and budget>0,"invalid starting slope")
    u,d = budget.numerator,budget.denominator
    active = terms
    if slope:
        active = [(a,v,w) for a,v,w in terms if a*d*slope<u*v]
    left = u+d*sum(a*w for a,v,w in active)
    right = d*(slope+sum(v*w for a,v,w in active))
    while True:
        keep = []
        new_left,new_right = left,right
        for a,v,w in active:
            if a*right>v*left:
                new_left -= d*a*w
                new_right -= d*v*w
            else:
                keep.append((a,v,w))
        if len(keep)==len(active):
            return F(left,right)
        active = keep
        left,right = new_left,new_right


def bounds(row,direction,weights,budget):
    rising = falling = 0
    front,back = [],[]
    for x,h,w in zip(row,direction,weights,strict=True):
        if not h:
            continue
        if not x:
            rising += abs(h)*w
            falling += abs(h)*w
        else:
            slope = (h if x>0 else -h)*w
            rising += slope
            falling -= slope
            (front if slope<0 else back).append((abs(x),abs(h),2*w))
    return -end(falling,back,budget),end(rising,front,budget)


@dataclass(frozen=True)
class Hull:
    limits: tuple
    axes: tuple
    volume: F

    @classmethod
    def make(cls,opt):
        w = opt.spec.weights
        slack = F(opt.spec.tolerance)*opt.spec.norm(opt.row)
        limits = tuple(bounds(opt.row,v,w,slack) for _,v in opt.directions)
        axes = tuple(opt.spec.coordinates(v,0) for _,v in opt.directions)
        m = len(axes)
        volume = F(determinant(axes),factorial(m)*opt.denominator**m)
        for lo,hi in limits:
            volume *= hi-lo
        require(volume>0,"singular hull")
        return cls(limits,axes,volume)

    def moments(self,opt):
        """Integral form of the uniform cross-polytope moment formulas."""
        common = lcm(*(t.denominator for pair in self.limits for t in pair))
        den = common*opt.denominator
        center = [z*common for z in opt.coords]
        endpoints = [tuple(v*(common//t.denominator)*t.numerator for v in axis)
                     for pair,axis in zip(self.limits,self.axes) for t in pair]
        factor = gcd(den,*center,*(v for row in endpoints for v in row))
        cols = [tuple(z//factor for z in t) for t in zip(*endpoints)]
        n = len(cols)
        offsets = [sum(c) for c in cols]
        mu = tuple((n+1)*(a//factor)+b for a,b in zip(center,offsets))
        cov = tuple(tuple((n+1)*sum(x*y for x,y in zip(r,s))-a*b
                          for s,b in zip(cols,offsets)) for r,a in zip(cols,offsets))
        d = (den//factor)*(n+1)
        return Frame(mu,cov,d,d*(n+2),1,tuple(range(n)))


def sensors(opt,gain,schedule):
    """Apply exact budget normalization with one integer quotient per value."""
    means,path = schedule
    spec = opt.spec
    H = tuple(zip(*spec.columns))
    budget = gain*F(spec.tolerance)*opt.real
    scale = [budget.denominator*w for w in spec.weights]
    den = budget.numerator*path[0].den
    root = np.array([(b*gain*path[0].den+sum(a*t for a,t in zip(row,means)))*v/den
                     for row,v,b in zip(H,scale,spec.base)])
    transform = []
    free = list(range(len(path)))
    for step in path:
        free = [free[i] for i in step.left]
        d = step.scale*budget.numerator
        transform.append([(row[step.label]*step.scale+sum(row[j]*t for j,t in zip(free,step.column)))*z/d
                          for row,z in zip(H,scale)])
    directions = np.array(transform)
    dual = np.array([a/(b*opt.denominator) for a,b in zip(opt.dual,spec.weights)])
    length = np.abs(directions)
    length[-1]*=.5
    return Sensors(root,directions,dual,[p.label for p in path],np.cumsum(length[::-1],axis=0)[::-1])


class Prepared(Task):
    """Same trained policy and trial functions with a precomputed hull."""
    def __init__(self,opt,bits,hull):
        require(type(bits) is int and bits>=0 and opt.spec.size>=2,"invalid precision or size")
        self.opt,self.h,self.gain = opt,opt.spec.size-1,1<<bits
        self.schedule = chain(hull.moments(opt),self.gain)
        self.sensors = sensors(opt,self.gain,self.schedule)
        self.nodes,self.log,self.feedback = {},{},{}
        self.lookups,self.submissions = 0,0
