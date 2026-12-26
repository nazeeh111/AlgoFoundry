"""Two new sources of signed measurement equations with known units.

The wave instrument samples displacements after a hyperbolic update.
The fringe instrument measures a spectrum with signed periodic gains.
The native observations have independent bounded errors.
"""
from dataclasses import asdict
from functools import cached_property
from fractions import Fraction as F
from hashlib import sha256,shake_256
from .fields import Field
from .two_attempts import require

FAMILIES=("wave","fringe")
PROFILES=("uniform","unequal","shift")
BINS=(19,23,29,31)


class SignedField(Field):
    def __post_init__(self):
        require(self.family in FAMILIES,"signed instrument")
        wave=self.family=="wave"
        require(self.height==(2 if wave else 1) and type(self.width) is int and self.width>=6,
                "instrument dimensions")
        require(len(self.target)==self.rank and all(type(i) is int for i in self.target)
                and any(self.target),"target")
        require(len(self.noise)==self.rank+self.size and all(type(i) is int and i>=1
                for i in self.noise),"noise units")
        require(2<=self.size<=self.width and len(set(self.channels))==self.size,"channel count")
        require(type(self.tolerance) is str and F(self.tolerance)>0,"accuracy")
        for q in self.channels:
            require(len(q)==2 and all(type(i) is int for i in q),"channel label")
            a,b=q
            if wave:
                require(0<=a<self.width and 1<=b<=5,"wave probe")
            else:
                require(1<=a<=self.width//2 and 0<=b<self.width,"modulation probe")

    @cached_property
    def extra(self):
        n=self.width
        if self.family=="wave":
            # Each unit circular stencil acts on slices (-1,0), in that order.
            def translate(row,k):
                return [row[b*n+(j-k)%n] for b in (0,1) for j in range(n)]
            impulse=[1]+[0]*(n-1)
            older=impulse+[0]*n
            current=[0]*n+impulse
            stencil=[current]
            for t in range(max(times for site,times in self.channels)):
                prior=4 if t==0 else 16
                future=[x+6*y+z-prior*w for x,y,z,w in zip(translate(current,-1),
                        current,translate(current,1),older,strict=True)]
                older,current=current,future
                stencil.append(current)
            return tuple(tuple(translate(stencil[t],site)) for site,t in self.channels)

        def tri(x):
            j=x%n
            return 3-(24*min(j,n-j)+n)//(2*n)
        return tuple(tuple(tri(k*j+phase) for j in range(n)) for k,phase in self.channels)


def setup(seed,family,level,s,repeat):
    stem=f"{family}-{level}-{s}-{repeat}"
    stream=shake_256(f"{seed}/signed/{stem}".encode()).digest(128)
    wave=family=="wave"
    n=10+2*level if wave else BINS[level]
    h=2 if wave else 1
    # Distinct positions on the ring or distinct positive spatial frequencies.
    choices=range(n) if wave else range(1,n//2+1)
    order=sorted(choices,key=lambda i:sha256(f"{seed}/{stem}/channel/{i}".encode()).digest())
    points=tuple((i,1+stream[j]%3 if wave else stream[j]%n) for j,i in enumerate(order[:s]))
    offset=stream[s]%n
    flip=(-1)**(stream[s+1]%2)
    for profile in PROFILES:
        uniform=profile=="uniform"
        shift=profile=="shift"
        raw=tuple(20 if uniform else 11+r%21 for r in stream[24:24+h*n])
        extra=[]
        for j,(i,b) in enumerate(points):
            noise=stream[96+j]
            if wave:
                extra.append((4 if uniform else 2+noise%6)*4**b)
            else:
                extra.append(18 if uniform else 9+noise%19)
        if wave:
            # Sum of initial velocities in one window or its spatial contrast.
            weight=tuple(flip*(1 if (i-offset)%n<n//2 else -int(shift)) for i in range(n))
            target=tuple(-z for z in weight)+weight
        elif shift:
            target=tuple(flip*(-1)**((i-offset)%n) for i in range(n))
        else:
            target=tuple(flip*(1 if (i-offset)%n<n//2 else -1) for i in range(n))
        spec=SignedField(family,h,n,target,raw+tuple(extra),points,"1/500" if shift else "1/100")
        yield dict(key=f"{stem}-{profile}",spec=asdict(spec))


def suite(seed,fixture=False):
    if fixture:
        require(seed=="signed-fixture","test identifier")
    else:
        require(len(seed)==40 and all(i in "0123456789abcdef" for i in seed),"public seed")
    for family in FAMILIES:
        for level in range(4):
            if fixture:
                yield from setup(seed,family,level,(3,6,7,9)[level],0)
                continue
            for s in range(6,10):
                for repeat in range(4):
                    yield from setup(seed,family,level,s,repeat)
