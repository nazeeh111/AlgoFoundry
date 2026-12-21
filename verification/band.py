"""Independent interval proof in the normalized Rademacher coordinates.

The designer bounds row N-2. Here row N is bounded directly. Enclose
the real optimum by two affine minorants, and rule out every integer
row at the previous gain using a truncated lower objective.
"""
from fractions import Fraction as F
from math import isqrt
from pathlib import Path
import argparse
import json


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def pi_interval():
    def arc(n):
        z=sum(F((-1)**j,n**(2*j+1)*(2*j+1)) for j in range(48))
        return z,z+F(1,97*n**97)
    a,b=arc(5)
    x,y=arc(239)
    return 16*a-4*y,16*b-4*x


PI=pi_interval()


def sqrt_floor(x):
    return isqrt(x.numerator//x.denominator)


def weights(N,D):
    """Construct probability intervals on the middle of the full row."""
    k=N//2
    left=F(4*k+1,4)+F(1,32*(k+1))
    right=F(4*k+1,4)+F(1,32*k)
    scale=F(D*N,N+1) if N%2 else F(D)
    lo=sqrt_floor(scale**2/(PI[1]*right))
    hi=sqrt_floor(scale**2/(PI[0]*left))+1
    i=k
    while (N-2*i)**2<=9*N:
        yield i,lo,hi
        if N-i!=i:
            yield N-i,lo,hi
        lo=lo*i//(N+1-i)
        hi=hi*i//(N+1-i)+1
        i-=1


class Check:
    def __init__(self,N):
        check(type(N) is int and N>=100,"invalid width")
        self.n=N
        self.h=N-4
        self.scale=1<<(80+4*N.bit_length())
        self.base=self.h*N*(N-1)
        self.rows=[]
        for i,l,u in weights(N,self.scale):
            z=N-2*i
            H=z*z-N
            A=self.h*N*H
            B=self.h*(H-2*z*(N-1)+N*(N-1))
            D=self.h*(N-1)*z-(N-2)*H
            check(B==4*self.h*i*(i-1)>0 and u>=l>=0,"weight enclosure")
            self.rows.append((A,B,D,l,u))
        self.mass=self.base*self.scale

    def T(self,v,C=1):
        return F(self.h*self.n*(C+self.h*v),2*C)

    def line(self,T):
        """An affine lower bound for all alpha,T and its optimizing alpha."""
        x,d=T.numerator,T.denominator
        points=sorted(((F(-a*d-c*x,b*d),k) for k,(a,b,c,l,u) in enumerate(self.rows)),
                      reverse=True)
        rest=self.mass
        y=slope=0
        for root,k in points:
            a,b,c,l,_=self.rows[k]
            take=2*l*b
            if take>=rest:
                return root,F(y*b-a*rest,b*self.mass),F(slope*b-c*rest,b*self.mass)
            rest-=take
            y-=2*l*a
            slope-=2*l*c
        raise ValueError("insufficient lower mass")

    def bound(self,alpha,T,upper):
        # Every upper check proves nonnegativity outside |W|<=3.
        if upper:
            d=F(self.n+alpha-F(self.n-2,self.h)*T,self.n-1)
            check(abs(alpha)<=1 and (T-2*alpha)**2<=4*self.n and F(24,25)<=d,
                  "outside sign missing")
        den=alpha.denominator*T.denominator
        p,t=int(den*alpha),int(den*T)
        neg=0
        for a,b,c,l,u in self.rows:
            v=a*den+b*p+c*t
            if v<0:
                neg-=v*(u if upper else l)
        return alpha+F(2*neg,den*self.mass)

    def real(self,record):
        N,h=self.n,self.h
        v,w=map(F,record["real"])
        alpha=F(N*h,4)*(1+(N-3)*v-w)
        above=self.bound(alpha,self.T(v),True)
        check(0<above<F(99,100),"insufficient real upper bound")
        x,y=[self.line(self.T(F(v)))[1:] for v in record["lines"]]
        # The minimizer has |alpha|<=1 and |T|<=2 sqrt(N)+2.
        r=2*isqrt(N)+4
        targets=[-r,r]
        if x[1]!=y[1]:
            T=(y[0]-x[0])/(x[1]-y[1])
            if abs(T)<r:
                targets.append(T)
        below=min(max(A+B*t for A,B in (x,y)) for t in targets)
        check(0<below<=above,"invalid real interval")
        return below,above

    def prove(self,record):
        N,h=self.n,self.h
        a=record["bits"]
        check(type(a) is int and 0<=a<=4*N.bit_length(),"invalid bit count")
        v,w=record["integer"]
        check(type(v) is int and type(w) is int,"integral coefficients")
        L,U=self.real(record)
        C=1<<a
        alpha=F(N*h*(C+(N-3)*v-w),4*C)
        J=self.bound(alpha,self.T(v,C),True)
        check(J<=F(101,100)*L-F(1,100*N**4),"insufficient acceptance margin")
        tested=0
        if a:
            Q=C//2
            check(Q<=8*N**2*(isqrt(N)+1),"outside tested gain range")
            # Expand in both directions up to the exact necessary cutoff.
            # This test uses no stored failed probes.
            origin=(-Q)//h
            tau=F(N*h,4*Q)
            for direction in (-1,1):
                u=origin if direction<0 else origin+1
                while True:
                    T=self.T(u,Q)
                    if abs(T)>2 and (abs(T)-2)**2>4*N:
                        break
                    point=self.line(T)[0]/tau
                    for choice in {point.__floor__(),point.__ceil__()}:
                        limit=self.bound(choice*tau,T,False)
                        check(limit>F(101,100)*U,"previous gain is not excluded")
                        tested+=1
                    u+=direction
        return dict(width=N,bits=a,terms=len(self.rows),checked=tested,
                    real_interval_pptr=(10**12*(U-L)).__ceil__(),
                    slack_ppb=(10**9*(F(101,100)*L-F(1,100*N**4)-J)).__floor__())


def verify(record):
    return Check(record["width"]).prove(record)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",type=Path,nargs="+")
    for path in p.parse_args().files:
        print(verify(json.loads(path.read_bytes())))
