"""Two test operators. No generator output is an example for fitting.

A ray samples a square field along a line with linear interpolation.
A moment instrument sees quantized Chebyshev moments of a binned signal.
Both give noisy scalar observations in addition to noisy input samples.
"""
from dataclasses import asdict
from fractions import Fraction
from functools import cached_property
from hashlib import sha256,shake_256
from .fields import Field
from .two_attempts import require


KINDS = ("ray","moment")
PROFILES = ("uniform","unequal","shift")
SIZES = ((5,6,7,8),(17,21,26,32))
TRIAL = "geometry-fixture"


def projection(n,axis,start,end):
    values = [0]*(n*n)
    for t in range(n):
        lower,b = divmod((n-1-t)*start+t*end,n-1)
        for i,weight in ((lower,n-1-b),(lower+1,b)):
            if weight:
                key = i*n+t if axis==0 else t*n+i
                values[key] += weight
    require(sum(values)==n*(n-1),"constant field response")
    return tuple(values)


def polynomial(n,k):
    """Round five times T_k at the midpoint grid, using exact recurrence."""
    a = [1]*n
    u = [2*i+1-n for i in range(n)]
    b = u
    d = 1
    for _ in range(k):
        a,b = b,[2*q*r-n*n*p for q,r,p in zip(u,b,a,strict=True)]
        d *= n
    return tuple(round(Fraction(5*p,d)) for p in a)


class Instrument(Field):
    def __post_init__(self):
        require(self.family in KINDS and type(self.width) is int and self.width>=4,"operator")
        require(type(self.height) is int and
                self.height==(self.width if self.family=="ray" else 1),"shape")
        require(len(self.target)==self.rank and any(self.target)
                and all(type(v) is int for v in self.target),"target")
        require(len(self.noise)==self.rank+self.size and
                all(type(v) is int and v>0 for v in self.noise),"uncertainty")
        require(type(self.tolerance) is str and Fraction(self.tolerance)>0,"budget")
        require(2<=len(set(self.channels))==self.size,"instrument labels")
        for c in self.channels:
            require(all(type(i) is int for i in c),"integer labels")
            if self.family=="ray":
                require(len(c)==3 and c[0] in (0,1) and all(0<=x<self.width for x in c[1:]),
                        "ray endpoints")
            else:
                require(len(c)==1 and 0<=c[0]<self.width,"degree")

    @cached_property
    def extra(self):
        op = projection if self.family=="ray" else polynomial
        return tuple(op(self.width,*c) for c in self.channels)


def devices_for(seed,family,level,s,rep,n):
    """Draw layouts without replacement, before computing a response.

    Rotate the ordered list if two unordered sets would coincide. Reserve
    the fixture layout when the scale and channel count match. Every
    proper nonempty circular window of a permutation is distinct.
    """
    ray = family=="ray"
    if ray:
        # The two full diagonals would repeat under axis transposition.
        pool = [(a,i,j) for a in range(2) for i in range(n) for j in range(n)
                if not (a==1 and abs(i-j)==n-1)]
        count = s
    else:
        pool = [(i,) for i in range(1,16)]
        count = s-1
    used = set()
    if seed!=TRIAL and s==(4,6,8,9)[level]:
        fixed = devices_for(TRIAL,family,level,s,0,n)
        used.add(frozenset(fixed))
    for j in range(rep+1):
        stem = f"{family}-{level}-{s}-{j}"
        def priority(coords):
            label = "/".join(map(str,coords))
            return sha256((seed+"/line/"+stem+"/"+label).encode()).digest()
        order = sorted(pool,key=priority)
        for start in range(len(order)):
            take = (order+order)[start:start+count]
            chosen = tuple(take) if ray else ((0,),*take)
            if frozenset(chosen) not in used:
                used.add(frozenset(chosen))
                break
        else:
            raise ValueError("no unused channels")
    return chosen


def build(seed,family,level,s,rep):
    key = f"{family}-{level}-{s}-{rep}"
    stream = shake_256((seed+"/instrument/"+key).encode()).digest(128)
    ray = family=="ray"
    n = SIZES[KINDS.index(family)][level]
    h = n if ray else 1
    devices = devices_for(seed,family,level,s,rep,n)
    sign = (-1)**(stream[0]%2)
    for tag in PROFILES:
        uniform = tag=="uniform"
        shift = tag=="shift"
        if ray:
            u,v = stream[1]%4,stream[2]%4
            side = (-1)**(stream[3]%2)
            target = tuple(sign*(1 if (2*i+1-n)*(1+u)+side*(2*j+1-n)*(1+v)>=0
                                 else -int(shift))
                           for i in range(n) for j in range(n))
        else:
            start = stream[1]%(n//2)
            length = n//3+stream[2]%max(1,n//6)
            target = tuple(sign*(1 if start<=i<start+length else -int(shift)) for i in range(n))
        noise = tuple(20 if uniform else 11+t%21 for t in stream[8:8+h*n])
        factor = n-1 if ray else 5
        uncertainty = tuple(factor*(12 if uniform else 6+t%13) for t in stream[96:96+s])
        instrument = Instrument(family,h,n,target,noise+uncertainty,devices,
                                "1/500" if shift else "1/100")
        yield dict(key=key+"-"+tag,spec=asdict(instrument))


def stream(seed):
    small = seed==TRIAL
    require(small or len(seed)==40 and all(t in "0123456789abcdef" for t in seed),"source revision")
    for family in KINDS:
        for level in range(4):
            for s in ([(4,6,8,9)[level]] if small else range(5,10)):
                for rep in range(1 if small else 8):
                    yield from build(seed,family,level,s,rep)
