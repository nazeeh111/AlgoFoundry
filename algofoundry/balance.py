"""Certify a saving over every fixed order from actual verifier traffic.

The monitor sees the decision and number of reads only. No path, sensor
value, price, rule number, training record or hypothetical query enters
the bound. Reset it for every group that can choose its own permutation.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache

from .convex import require
from .readout import COUNT,Q,catalog,readings
from .fields import Field


@lru_cache(maxsize=1)
def polarity():
    """One verdict sign per support of the smallest possible size."""
    seen={}
    for row in catalog():
        pair=tuple(j for j,v in enumerate(row[:-1]) if v)
        require(len(pair)>=2,"proof too short")
        if len(pair)==2:
            sign=row[-1]<0
            require(seen.setdefault(pair,sign)==sign,"two verdicts share a pair")
    require(set(seen.values())=={False,True},"missing verdict")
    return tuple(sorted(seen.items()))


@dataclass(slots=True)
class Monitor:
    passed:int=0
    failed:int=0
    direct:int=0
    paid:int=0

    def __post_init__(self):
        polarity()
        require((self.passed,self.failed,self.direct,self.paid)==(0,0,0,0),"start empty")

    def accept(self,verdict,n):
        require(type(n) is int and 2<=n<=COUNT,"invalid bill")
        if verdict is None:
            require(n==COUNT,"premature direct request")
            self.direct+=1
        elif verdict is True:
            self.passed+=1
        elif verdict is False:
            self.failed+=1
        else:
            raise ValueError("unexpected verdict")
        self.paid+=n

    @property
    def floor(self):
        return 2*(self.passed+self.failed)+COUNT*self.direct+min(self.passed,self.failed)

    def report(self):
        return dict(pass_count=self.passed,fail_count=self.failed,direct=self.direct,paid=self.paid,
                    lower=self.floor,saved=self.floor-self.paid)


def parameters(h,d):
    """An exact family of calibrated duplicate sensors. h is the number
    of binary choices. d is the minimum common precision in bits."""
    require(type(h) is int and h>0 and h%2==1 and type(d) is int and d>=11,"odd h, depth >=11")
    m=1<<d
    r=64*m+2*h+1
    return m,r,(h+2)*r,F(h*(m-1),2)


def instance(h,d):
    """An ordinary nonnegative measurement matrix, independent of learned weights."""
    m,r,mu,budget=parameters(h,d)
    n=h+1
    a=tuple(m if i<h else m//2 for i in range(n))
    # A factorization into rows and columns is irrelevant to this instrument.
    return Calibrated("calibrated",1,n,(r,)*n,(1,)*(2*n),
        tuple(tuple(a[i]*int(i==j) for j in range(n)) for i in range(n)),str(budget/mu))


class Calibrated(Field):
    """Use the identity-block measurement chart with larger calibration factors."""
    def __post_init__(self):
        n=self.width
        require(self.family=="calibrated" and self.height==1 and type(n) is int and n>=2,"shape")
        require(len(self.target)==n and all(type(i) is int and i>0 for i in self.target),"target")
        require(len(self.channels)==n and all(len(a)==n and
            all(type(v) is int and (v>0 if i==j else v==0) for j,v in enumerate(a))
            for i,a in enumerate(self.channels)),"diagonal calibration")
        require(self.noise==(1,)*(2*n) and F(self.tolerance)>0,"noise bounds")

    @property
    def extra(self):
        return self.channels


def physical(h,d,k):
    """Exact readings by the number k of alternative rounding moves.

    The mean shift on the last uncommitted sensor is a rank-one
    Schur complement. This formula does not require a 2**h tree.
    """
    require(type(k) is int and 0<=k<=h,"alternative count")
    m,r,mu,budget=parameters(h,d)
    p=h+2
    ratio=(F(1,p)-F(k*(m*m-1),p*(m*m+1))/budget)/(1-F(2*h,p*(m*m+1)))
    c=m//2
    eta=2*budget*ratio/(c*c-1)
    require(0<eta<F(1,2),"last rounding")
    def value(t):
        gap=eta*(1-F(t,100))
        return (k*(m-1)+c*abs(gap)-gap)/budget
    return readings(value)


def rounded(h,d,k):
    return tuple(round(Q*v) for v in physical(h,d,k))
