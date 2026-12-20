"""Standalone rational check of the Gaussian limits for one missing value.

All decimal guesses are inputs to inequalities. No binary floats, optimizer,
distribution library or learned model is used.
"""
from fractions import Fraction as F
from math import isqrt,factorial


def check(ok):
    if not ok:
        raise ValueError("Gaussian enclosure failed")


def arc(q):
    # arctan(1/q) is bracketed by successive alternating truncations.
    a=sum(F((-1)**j,(2*j+1)*q**(2*j+1)) for j in range(18))
    return a,a+F(1,37*q**37)


def root(x):
    scale=10**20
    m=isqrt((x*scale**2).__floor__())
    return F(m,scale),F(m+1,scale)


def mass():
    a,b=arc(5)
    c,d=arc(239)
    # Machin's formula for pi, then the Gaussian half-line mass.
    return root(8*a-2*d)[0],root(8*b-2*c)[1]


def h(x,integral=False):
    check(0<=x<=1)
    def term(j):
        v=(-x*x/2)**j/factorial(j)
        return v*x/(2*j+1) if integral else v
    lo=sum(term(j) for j in range(18))
    return lo,lo+term(18)


def norm(t,guess):
    # Choose r so that L=-(r+t/2), U=r-t/2 enclose half the mass.
    a,b=mass()
    l=F(guess)
    u=l+F(1,10**10)
    check(0<l-t/2<u+t/2<1)
    check(h(l+t/2,True)[1]+h(l-t/2,True)[1]<a)
    check(h(u+t/2,True)[0]+h(u-t/2,True)[0]>b)
    lower=(l+t/2)*h(u-t/2)[0]+(l-t/2)*h(u+t/2)[0]
    upper=(u+t/2)*h(l-t/2)[1]+(u-t/2)*h(l+t/2)[1]
    return lower/b,upper/a


def show(name,bounds):
    x,y=bounds
    m=(10**8*x).__floor__()
    check(y<F(m+2,10**8))
    print(name,m,"to",m+2,"times 10^-8")


def verify():
    a,b=mass()
    base=norm(F(0),"0.6744897501")
    low=norm(F(19,100),"0.6775381602")
    high=norm(F(21,100),"0.6782149977")
    limit=tuple(v*F(101,100) for v in base)
    check(low[1]<limit[0]<limit[1]<high[0])
    # For E|Z^2-c| the absolute error is
    # 1-c + 2((c-1) area(sqrt(c))+sqrt(c) h(sqrt(c)))/mass.
    y,z=root(F(1,2))
    first=y*h(z)[0]-h(z,True)[1]/2
    last=z*h(y)[1]-h(y,True)[0]/2
    check(0<first<last)
    half=(F(1,2)+2*first/b,F(1,2)+2*last/a)
    one=(2*h(F(1))[0]/b,2*h(F(1))[1]/a)
    check(half[1]<limit[0] and min(F(1),one[0])>limit[1])
    # For h=3*2^r the largest limiting eta at the claimed depth
    # is 3 sqrt(3)/32. The smallest at the preceding depth is
    # 3 sqrt(6)/32. Compare squares to avoid irrational rounding.
    check(F(27,1024)<F(19,100)**2 and F(54,1024)>F(21,100)**2)
    for key,pair in zip(("F(0)","F(.19)","1.01 F(0)","F(.21)","E|Z^2-1/2|","E|Z^2-1|"),
                        (base,low,limit,high,half,one)):
        show(key,pair)
    print("Both dyadic sequences certified")


if __name__=="__main__":
    verify()
