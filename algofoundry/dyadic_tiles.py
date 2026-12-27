"""Exact monotone search for a single global dyadic tile in two dimensions."""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from typing import Callable


def require(ok,message):
    if not ok:
        raise ValueError(message)


def power(n):
    return type(n) is int and n>0 and n&(n-1)==0


def ceil(n,d):
    return (n+d-1)//d


@dataclass(frozen=True)
class Staircase:
    """An exclusive end column and a positive height per run, tallest first."""
    runs:tuple[tuple[int,int],...]

    def __post_init__(self):
        require(self.runs,"empty shape")
        left,last=0,None
        for right,height in self.runs:
            require(type(right) is type(height) is int and right>left and height>0,"bad run")
            require(last is None or height<last,"heights must decrease")
            left,last=right,height

    def count(self,width,height):
        require(power(width) and power(height),"expected powers of two")
        left=0
        total=0
        for right,z in self.runs:
            stop=ceil(right,width)
            total+=(stop-left)*ceil(z,height)
            left=stop
        return total


@dataclass(frozen=True)
class Layout:
    entries:int
    width:int
    height:int
    probes:int

    @property
    def slots(self):
        return self.entries*self.width*self.height

    def row(self):
        return dict(entries=self.entries,width=self.width,height=self.height,
                    probes=self.probes,slots=self.slots)


def exact(count:Callable[[int,int],int],capacity:int)->Layout:
    """Follow the feasible boundary. Count must price the same set at every call."""
    require(power(capacity),"capacity must be a positive power of two")
    u,v=1,capacity
    probes=0
    winner=None
    while u<=capacity and v>=1:
        fee=count(u,v)
        require(type(fee) is int and fee>0,"empty or invalid response")
        probes+=1
        if u*v*fee>capacity:
            v//=2
        else:
            if winner is None or fee<winner[0]:
                winner=fee,u,v
            u*=2
    require(winner is not None,"no layout fits")
    return Layout(*winner,probes)


def greedy(count,capacity,prefer_width=True):
    """One-step minimization, continuing through ties and plateaus."""
    require(power(capacity),"capacity must be a positive power of two")
    u,v=1,1
    h=count(u,v)
    require(type(h) is int and 0<h<=capacity,"no layout fits")
    probes=1
    while True:
        x=count(2*u,v)
        y=count(u,2*v)
        probes+=2
        if min(x,y)*2*u*v>capacity:
            return Layout(h,u,v,probes)
        if x<y or (x==y and prefer_width):
            h=x
            u*=2
        else:
            h=y
            v*=2


def sharp(m:int,strict=False,square=False)->Staircase:
    require(power(m) and m>=4,"M must be a power of two at least four")
    if square:
        return Staircase(((1,2*m-int(strict)),(2*m-1,m),(4*m-1,m-1)))
    runs=((1,2*m-1),(2*m-1-int(strict),m-1))
    if strict:
        runs+=((2*m-1,m-3),)
    return Staircase(runs)


def example(m,square=False):
    cap=(4 if square else 2)*m*m
    rows=[]
    for changed in (False,True):
        shape=sharp(m,changed,square)
        opt=exact(shape.count,cap)
        bad=greedy(shape.count,cap)
        require((opt.width,opt.height,opt.entries)==(1,m,cap//m),"optimum")
        require((bad.width,bad.height,bad.entries)==(2,1,cap//2-(1 if square else 2)*changed),"first failure")
        rows.append(dict(strict=changed,columns=shape.runs,points=shape.count(1,1),
                         greedy=bad.row(),exact=opt.row()))
    return dict(parameter=m,capacity=cap,examples=rows)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("m",nargs="?",type=int,default=128)
    p.add_argument("--square",action="store_true",help="even number of bits")
    args=p.parse_args()
    print(json.dumps(example(args.m,args.square),indent=2))
