"""Learn where to center integer filter search.

A model chooses a rational translation of the starting point and the
quadratic form that transmits subsequent rounding displacements. Search
always retains two prefixes and submits at most two final formulas.
The training sweep covers a whole integer parameter range by certifying
the arithmetic decisions made along each beam trace.
"""
from dataclasses import dataclass
from itertools import chain
from math import gcd, isqrt, lcm
from operator import mul
from typing import NamedTuple

from .rounding import frame, nearest
from .two_attempts import require

UNIT = 1 << 15
CHARTS = ("incident", "dual")
TICKS = 10**6


def reduced(matrix):
    div = gcd(*chain.from_iterable(matrix))
    require(div > 0, "zero matrix")
    return tuple(tuple(x//div for x in row) for row in matrix)


def adjugate(matrix):
    """Positive definite integer matrix. Fraction-free Gauss-Jordan."""
    n = len(matrix)
    rows = [list(row)+[int(i==j) for j in range(n)] for i,row in enumerate(matrix)]
    prev = 1
    for k in range(n):
        head = rows[k]
        p = head[k]
        require(p > 0, "metric is not positive definite")
        for i in range(n):
            if i != k:
                row = rows[i]
                f = row[k]
                rows[i] = [(p*v-f*u)//prev for u,v in zip(head,row,strict=True)]
        prev = p
    result = tuple(tuple(r[n:]) for r in rows)
    require(all(sum(a*b for a,b in zip(matrix[i],result[j],strict=True)) ==
                (prev if i==j else 0) for i in range(n) for j in range(n)),
            "inexact metric inversion")
    return result


def dual_metric(opt):
    """Penalize displacements by the product of one-sided dual slacks.

    A one-percent floor keeps active readings in the metric. No integer
    response, depth-search witness or branch label enters this matrix.
    """
    scale = tuple(w*opt.denominator for w in opt.spec.weights)
    require(all(abs(y)<=w for y,w in zip(opt.dual,scale,strict=True)), "dual bound")
    factors = [max(w*w,100*(w*w-y*y)) for w,y in zip(scale,opt.dual,strict=True)]
    H = opt.spec.columns
    return reduced([[sum(a*b*f for a,b,f in zip(x,y,factors,strict=True))
                     for y in H] for x in H])


class Lift(NamedTuple):
    pivot:int
    scale:int
    column:tuple
    previous:int


def geometry(opt, raw, name):
    """Compute the entire response to changing a pivot by one unit.

    Columns give the changes of free coordinates. The two elimination
    schemes represent the same conditioning operation for different metrics.
    """
    spec = opt.spec
    s = spec.size
    require(name in CHARTS and s >= 2, "invalid chart")
    dual = name == "dual"
    matrix = dual_metric(opt) if dual else reduced(raw.cov)
    ids = list(range(s))
    previous = 1
    while ids:
        local = adjugate(matrix) if dual else matrix
        j = min(range(len(ids)),key=lambda k:local[k][k])
        p = local[j][j]
        require(p > 0, "invalid conditional variance")
        col = [0]*s
        for label,val in zip(ids,local[j],strict=True):
            col[label] = val
        yield Lift(ids[j],p,tuple(col),previous)
        other = [i for i in range(len(ids)) if i != j]
        if dual:
            matrix = tuple(tuple(matrix[i][k] for k in other) for i in other)
        else:
            matrix = tuple(tuple((p*matrix[i][k]-matrix[j][i]*matrix[j][k])//previous
                                 for k in other) for i in other)
        previous = p
        ids.pop(j)


def descriptors(raw,gain):
    """Exact micro-units of coordinate spread, summarized without task IDs."""
    den = raw.den*raw.scale
    values = [isqrt(row[j]*(TICKS*gain)**2//den) for j,row in enumerate(raw.cov)]
    n = len(values)
    avg = sum(values)
    variance = n*sum(v*v for v in values)-avg*avg
    return dict(mean=avg//n, largest=max(values), smallest=min(values),
                spread=isqrt(variance)//n)


class Proposal(NamedTuple):
    path:str
    coords:tuple


class Window:
    """Intersect inclusive integer half-lines that contain the starting tick."""
    def __init__(self,at,stop):
        require(type(at) is int and type(stop) is int and 0 <= at <= stop, "tick range")
        self.at = at
        self.stop = stop

    def guard(self,value,slope):
        # Require value + (tick-at)*slope >= 0. The intercept is local.
        require(value >= 0, "inconsistent inequality")
        if slope < 0:
            self.stop = min(self.stop,self.at+value//(-slope))

    def closest(self,z,t,d):
        """Round to nearest, ties to even, and keep the rounded integer."""
        n = nearest(z,d)
        r = 2*(z-d*n)
        self.guard(d+r-(n&1),2*t)
        self.guard(d-r-(n&1),-2*t)
        return n

    def options(self,z,t,d):
        n = self.closest(z,t,d)
        if z >= d*n:
            self.guard(z-d*n,t)
            return n,n+1
        self.guard(d*n-z-1,-t)
        return n,n-1

    def magnitude(self,z,t):
        if z > 0 or (z == 0 and t >= 0):
            self.guard(z,t)
            return z,t
        self.guard(-z,-t)
        return -z,-t



def dot(a,b):
    # All arguments come from templates of fixed, matching widths.
    return sum(map(mul,a,b))


def linear_forms(opt,bits,style,raw,unit):
    """Each pivot and forecast is affine in the tick and earlier choices.

    Propagate columns for (1, tick, fixed integer values), adding just
    one column per step. All candidates at one depth share a positive
    score denominator. Discard it after reducing the common factor.
    """
    s = opt.spec.size
    coordinates = tuple(zip(*opt.spec.columns))
    D = lcm(raw.den,opt.denominator)
    start = tuple(x*(D//opt.denominator)*(1<<bits) for x in opt.coords)
    direction = tuple(x*(D//raw.den)*(1<<bits)-v for x,v in zip(raw.mean,start,strict=True))
    terms = (tuple(x*unit for x in start),direction)
    original = d = D*unit
    schedule = tuple(geometry(opt,raw,style))
    centers = []
    forecasts = []
    for j,(i,p,column,prev) in enumerate(schedule):
        pivot = tuple(v[i] for v in terms)
        common = gcd(d,*pivot)
        centers.append((tuple(x//common for x in pivot),d//common))
        if j==s-1:
            break
        # Conditioning fixes coordinate i. Its change propagates along
        # column/p. The previous principal determinant divides exactly.
        terms = tuple(tuple((p*u-v[i]*w)//prev for u,w in zip(v,column,strict=True))
                      for v in terms)+(tuple(original*w for w in column),)
        d = p*original
        # The score uses three quarters of the next innovation. Its
        # nearest choice is a final, provisional input to this form.
        k,P,L,_ = schedule[j+1]
        spaced = tuple(tuple(4*P*u-3*v[k]*w for u,w in zip(v,L,strict=True))
                       for v in terms)+(tuple(3*d*w for w in L),)
        den = 4*d*P
        divisor = gcd(den,*chain.from_iterable(spaced))
        den //= divisor
        reduced_terms = [tuple(x//divisor for x in v) for v in spaced]
        rows = []
        for row,w,base in zip(coordinates,opt.spec.weights,opt.spec.base,strict=True):
            affine = [w*dot(row,t) for t in reduced_terms]
            affine[0] += w*den*(1<<bits)*base
            rows.append(tuple(affine))
        forecasts.append(tuple(rows))
    return tuple(centers),tuple(forecasts),tuple(j.pivot for j in schedule)


@dataclass(frozen=True)
class Chart:
    centers:tuple
    forecasts:tuple
    order:tuple
    unit:int

    @classmethod
    def build(cls,opt,bits,style="incident",unit=UNIT,raw=None):
        require(type(bits) is int and bits>=0 and type(unit) is int and unit>=1,"gain or unit")
        return cls(*linear_forms(opt,bits,style,raw or frame(opt),unit),unit)

    def cell(self,at,stop=None):
        """Both ordered submissions are constant through the right endpoint."""
        guard = Window(at,2*self.unit if stop is None else stop)
        require(guard.stop <= 2*self.unit,"outside translation interval")
        live = [("",(1,at))]
        for j,forms in enumerate(self.forecasts):
            last = j+1 == len(self.forecasts)
            a,d = self.centers[j]
            b,c = self.centers[j+1]
            candidates = []
            for key,past in live:
                for bit,n in enumerate(guard.options(dot(a,past),a[1],d)):
                    child = (*past,n)
                    path = key+str(bit)
                    final = guard.closest(dot(b,child),b[1],c)
                    point = (*child,final)
                    price = slope = 0
                    for h in forms:
                        v,t = guard.magnitude(dot(h,point),h[1])
                        price += v
                        slope += t
                    candidates.append((price,path,slope,child,final))
            candidates.sort()
            # Internal order of the two survivors only matters at the end.
            for i in range(2):
                value,key,t,_,_ = candidates[i]
                start = 1 if i==0 and last else 2
                for other,path,r,_,_ in candidates[start:]:
                    guard.guard(other-value-int(path<key),r-t)
            if last:
                out = []
                for _,key,_,child,final in candidates[:2]:
                    assigned = dict(zip(self.order,(*child[2:],final),strict=True))
                    out.append(Proposal(key,tuple(assigned[k] for k in range(len(assigned)))))
                return guard.stop,tuple(out)
            live = [(path,x) for _,path,_,x,_ in candidates[:2]]
        raise AssertionError("no binary choice")

    def segments(self):
        low = 0
        while low<=2*self.unit:
            high,choices = self.cell(low)
            yield low,high,choices
            low = high+1

    def represents(self,coords):
        """All ticks for which this supplied filter is on some legal path.

        Given a fixed integer prefix, the remaining centers are affine.
        The two admissible integers at mean m are floor(m), floor(m)+1,
        including exact integers. The final coordinate uses nearest-even.
        There is no search or call to the price function.
        """
        require(len(coords)==len(self.order) and all(type(n) is int for n in coords),
                "nonintegral reference")
        lower,upper = 0,2*self.unit
        prefix = (1,0)
        for j,(coeffs,d) in enumerate(self.centers):
            a,b = dot(coeffs,prefix),coeffs[1]
            n = coords[self.order[j]]
            if j+1==len(coords):
                lo,hi = (2*n-1)*d+(n&1), (2*n+1)*d-(n&1)
                a,b = 2*a,2*b
            else:
                lo,hi = (n-1)*d,(n+1)*d-1
            if b<0:
                lo,hi,a,b = -hi,-lo,-a,-b
            if b:
                lower = max(lower,-((a-lo)//b))
                upper = min(upper,(hi-a)//b)
            elif not lo<=a<=hi:
                return None
            if lower>upper:
                return None
            prefix = (*prefix,n)
        return lower,upper
