"""Exact linear measurements of an unrestricted field with noisy extra channels.

One family adds delayed samples of discrete diffusion on a ring. The
other adds integrated exposures of a rectangular image. In both families
the raw measurements are present as a noisy identity block.
"""
from dataclasses import dataclass,asdict
from fractions import Fraction
from functools import cached_property
from hashlib import shake_256
from math import comb

from .prediction import dot
from .two_attempts import require


@dataclass(frozen=True)
class Field:
    family: str
    height: int
    width: int
    target: tuple
    noise: tuple
    channels: tuple
    tolerance: str

    def __post_init__(self):
        require(self.family in ("heat","aperture"),"field family")
        require(all(type(x) is int and x>=1 for x in (self.height,self.width)),"field dimensions")
        require((self.height==1)==(self.family=="heat"),"field shape")
        require(isinstance(self.target,tuple) and len(self.target)==self.rank and
                all(type(x) is int for x in self.target) and any(self.target),"target")
        require(isinstance(self.channels,tuple) and self.size>=2,"free readings")
        for c in self.channels:
            require(type(c) is tuple and all(type(x) is int for x in c),"channel type")
            if self.family=="heat":
                require(len(c)==2 and 0<=c[0]<self.width and 1<=c[1]<=16,"diffusion channel")
            else:
                require(len(c)==self.rank and all(0<=x<=3 for x in c) and any(c),"mask")
        require(len(self.noise)==self.rank+self.size and
                all(type(x) is int and x>=1 for x in self.noise),"uncertainty bounds")
        require(type(self.tolerance) is str and Fraction(self.tolerance)>0,"tolerance")

    @classmethod
    def parse(cls,data):
        return cls(**dict(data,target=tuple(data["target"]),noise=tuple(data["noise"]),
                          channels=tuple(tuple(c) for c in data["channels"])))

    @property
    def rank(self):
        return self.height*self.width

    @property
    def n(self):
        return self.rank+self.size-1

    @property
    def size(self):
        return len(self.channels)

    @property
    def weights(self):
        return self.noise

    @cached_property
    def extra(self):
        if self.family=="aperture":
            return self.channels
        rows=[]
        for site,time in self.channels:
            row=[0]*self.width
            for j in range(2*time+1):
                row[(site+j-time)%self.width]+=comb(2*time,j)
            require(sum(row)==4**time,"lost heat")
            rows.append(tuple(row))
        return tuple(rows)

    @cached_property
    def reverse(self):
        return tuple(tuple(int(i==j) for i in range(self.size)) for j in range(self.size))

    @cached_property
    def columns(self):
        return tuple(tuple(-x for x in row)+unit for row,unit in zip(self.extra,self.reverse))

    @cached_property
    def base(self):
        return self.target+(0,)*self.size

    def coordinates(self,row,gain):
        return tuple(row[self.rank:])

    def construct(self,coords,gain):
        # Coefficients on raw channels compensate the extra channels exactly.
        return tuple(gain*t-dot(weights,coords) for t,weights in zip(self.target,zip(*self.extra)))+tuple(coords)

    def norm(self,row):
        return dot(map(abs,row),self.weights)

    def test(self,row,gain):
        require(len(row)==self.n+1 and type(gain) is int and gain>0 and
                all(type(v) is int for v in row),"integer filter")
        response=list(row[:self.rank])
        for r,s in zip(self.extra,row[self.rank:]):
            for j,u in enumerate(r):
                response[j]+=s*u
        require(response==[gain*t for t in self.target],"wrong measurement")
        return self.norm(row)

    def measure(self,values):
        require(len(values)==self.rank and all(type(v) is int for v in values),"initial field")
        return tuple(values)+tuple(dot(a,values) for a in self.extra)


PROFILES = ("uniform","unequal","shift")
SIZES = ((3,4),(4,4),(4,5),(5,5),(5,6),(6,6))


def instrument(seed, family, level, s, repeat, fixture):
    """Generate one physical setup. The three profiles use the same instrument."""
    label=f"{seed}/field/{family}/{level}/{s}/{repeat}"
    if fixture:
        h,w=(1,5+level) if family=="heat" else (2,3+level)
    else:
        h,w=(1,12+3*level) if family=="heat" else SIZES[level]
    n=h*w
    a=shake_256(label.encode()).digest(2+n*s+n+s)
    offset=a[0]%(w if family=="heat" else h)
    reverse=a[1]%2
    channels=[]
    for j in range(s):
        block=a[2+n*j:2+n*(j+1)]
        if family=="heat":
            # One probe per disjoint arc, with independent observation times.
            lo,hi=w*j//s,w*(j+1)//s
            pos=lo+block[0]%(hi-lo)
            channels.append(((pos+offset)%w,1+block[1]%4))
        else:
            values=[z%4 for z in block]
            # Rotate two reference positions to guarantee open and closed pixels.
            values[j%n],values[(j+1)%n]=3,0
            channels.append(tuple(values))
    errors=a[2+n*s:]
    for name in PROFILES:
        uniform=name=="uniform"
        shift=name=="shift"
        if family=="heat":
            inside=[(k-offset)%w<(w+1)//2 for k in range(w)]
        else:
            inside=[(j-offset)%h<(h+1)//2 for j in range(h) for _ in range(w)]
        target=tuple((1 if inside[k]!=bool(reverse) else -int(shift)) for k in range(n))
        noise=[18 if uniform else 11+z%19 for z in errors[:n]]
        for c,z in zip(channels,errors[n:]):
            if family=="heat":
                noise.append((3 if uniform else 2+z%4)*4**c[1])
            else:
                noise.append(18 if uniform else 9+z%22)
        spec=Field(family,h,w,target,tuple(noise),tuple(channels),"1/500" if shift else "1/100")
        key=f"{family}-{level}-{s}-{repeat}-{name}"
        yield dict(key=key,spec=asdict(spec))


def suite(seed,fixture=False):
    if fixture:
        require(seed=="fixtures","fixture identity")
    else:
        require(len(seed)==40 and all(c in "0123456789abcdef" for c in seed),"revision seed")
    for family in ("heat","aperture"):
        for level in range(2 if fixture else len(SIZES)):
            for s in (range(2,4) if fixture else range(4,10)):
                for repeat in range(1 if fixture else 2):
                    yield from instrument(seed,family,level,s,repeat,fixture)
