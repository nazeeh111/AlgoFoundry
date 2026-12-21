"""Design a compressed filter for a gap at site one with two free entries.

Decimal arithmetic merely proposes certificates for fixed Gaussian constants.
All final inequalities are independently checked with integers and fractions.
A None minimum means that the upper bound did not settle the minimum.
"""
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt
from pathlib import Path
import argparse
import json
from .scan import check
from .scan_search import save


def digits_for(bits):
    # The rational upper bound .302 exceeds log10(2).
    return max(12,5+(302*bits+999)//1000)


def arctan(den,places):
    x=D(1)/den
    x2=-x*x
    answer=x
    for i in range(1,2*places+8):
        x*=x2
        answer+=x/(2*i+1)
    return answer


def normal(x,places):
    y=-x*x/2
    current=area=x
    for j in range(1,places+12):
        current*=y/j
        new=area+current/(2*j+1)
        if area==new:
            break
        area=new
    return area,y.exp()


def median(t,mass,p):
    r=D(".675")
    for _ in range(p.bit_length()+6):
        a,u=normal(r-t/2,p)
        b,v=normal(r+t/2,p)
        shift=(mass-a-b)/(u+v)
        if r+shift==r:
            break
        r+=shift
    a,u=normal(r-t/2,p)
    b,v=normal(r+t/2,p)
    return r,(r+t/2)*u+(r-t/2)*v,u-v


def newton(p):
    """Propose, then check an enclosure for the critical phase and offset."""
    with localcontext() as ctx:
        ctx.prec=p+24
        mass=(8*arctan(5,ctx.prec)-2*arctan(239,ctx.prec)).sqrt()
        zero,base,_=median(D(0),mass,ctx.prec)
        t=D(".2")
        for _ in range(p.bit_length()+5):
            r,value,derivative=median(t,mass,ctx.prec)
            update=(D("1.01")*base-value)/derivative
            if t+update==t:
                break
            t+=update
        n=10**p
        k=int(t*n)
        rl=median(D(k-1)/n,mass,ctx.prec)[0]
        rh=median(D(k+2)/n,mass,ctx.prec)[0]
        proposal=dict(digits=p,critical=k,radii=[int(x*n*10**5) for x in (zero,rl,rh)])
    return proposal


def bisect(p):
    """Integer fallback. Increasing precision shrinks both phase brackets."""
    from verification.wide import half_mass,gaussian
    den=10**p
    unit=10**(13+len(str(p)))
    D=den*10**5*unit
    m,_=half_mass(D)
    def bounds(k):
        h=k*unit*10**5//2
        left,right=6*den*10**4,8*den*10**4
        while right-left>1:
            mid=(left+right)//2
            if gaussian(mid*unit-h,D)[1]+gaussian(mid*unit+h,D)[1]<m:
                left=mid
            else:
                right=mid
        a=left*unit
        b=(right+2)*unit
        lo=(a+h)*gaussian(b-h,D)[2]+(a-h)*gaussian(b+h,D)[2]
        hi=(b+h)*gaussian(a-h,D)[3]+(b-h)*gaussian(a+h,D)[3]
        return right,lo,hi
    zero,low,_=bounds(0)
    i,j=19*den//100,21*den//100
    while i+1<j:
        k=(i+j)//2
        if bounds(k)[2]*100<101*low:
            i=k
        else:
            j=k
    return dict(digits=p,critical=j,radii=[zero,bounds(j-1)[0],bounds(j+2)[0]])


@lru_cache(None)
def constants(p):
    from verification.wide import enclosure
    try:
        proof=newton(p)
        return proof,enclosure(proof)
    except (ArithmeticError,ValueError):
        proof=bisect(p)
        return proof,enclosure(proof)


def analyze(N):
    check(type(N) is int and N>=4,"width must be an integer of at least four")
    h=N-4
    if h>=8192 and h&(h-1)==0:
        v=-h//2
        a=2*(h.bit_length()-1)-1
        return dict(width=N,upper=a,minimum=a,integer=[v,v-1],route="power")
    if N<65536:
        return dict(width=N,upper=None,minimum=None,integer=None,route="small")
    p=digits_for(N.bit_length())
    proof,(low,high,lower_alpha,upper_alpha)=constants(p)
    check(upper_alpha-lower_alpha<1/F(N),"constant precision")
    target=(upper_alpha+lower_alpha)/2
    m=isqrt(N)
    def values(bits):
        C=1<<bits
        v=round(F(-C,h))
        return F(h*N,4*C),F(h*abs(C+h*v),2*C),v
    def feasible(a):
        step,ratio,v=values(a)
        if 25*step>2:
            return False
        delta=step/2+F(1,N)
        left=min(F(7,100),low-ratio*(m+1)-F(5,4*m))
        return left>=25*(delta*delta+F(8,25*m)+F(38,N))
    a,b=0,3*N.bit_length()+2
    check(feasible(b) and not feasible(a),"no initial bracket")
    while b-a>1:
        j=(a+b)//2
        if feasible(j):
            b=j
        else:
            a=j
    step,ratio,v=values(b)
    w=(1<<b)+(N-3)*v-round(target/step)
    old,q,_=values(b-1)
    blocked=old>1 or m*q>=high+F(6,m)+F(500,N)
    return dict(width=N,upper=b,minimum=b if blocked else None,integer=[v,w],route="normal",proof=proof)


def design(N):
    from verification.wide import verify
    data=analyze(N)
    verify(data)
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("width",type=int)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    try:
        result=design(a.width)
        if a.out:
            a.out.parent.mkdir(parents=True,exist_ok=True)
            save(a.out,result)
        print(json.dumps(result,indent=2))
    except (ValueError,OSError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
