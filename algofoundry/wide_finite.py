"""Find short finite certificates for the gaps between two width proofs.

Use the orthogonal quadratic identity in docs/wide-certificate.md.
Only a central band of binomial weights is needed. The independent
reader works in the original two numerator coefficients instead.
"""
from fractions import Fraction as F
from math import comb,isqrt
from .scan import check


def find(N,depth):
    h=N-4
    C=1<<depth
    start=(N-isqrt(9*N)+1)//2
    stop=N-start
    full=h*N*(N-1)*(1<<N)
    data=[]
    m=comb(N,start)
    for i in range(start,stop+1):
        z=N-2*i
        H=z*z-N
        a=h*N*H
        b=h*4*i*(i-1)
        d=h*(N-1)*z-(N-2)*H
        data.append((a,b,d,i,m))
        m=m*(N-i)//(i+1)

    def median(T):
        # A + alpha B + T D. All B >= 0 and E[B] = 1 after scaling.
        # Sweep downwards from +infinity. The omitted roots are to
        # the left and contribute their positive sign.
        order=sorted(((F(-a-T*d,b),i,m*b) for a,b,d,i,m in data),reverse=True)
        remaining=full
        for alpha,i,w in order:
            remaining-=2*w
            if remaining<=0:
                return alpha,i
        raise ValueError("median outside band")

    def parameters(q):
        alpha,i=median(q)
        v=F(-1,h)+F(2*q,h*h*N)
        w=1+(N-3)*v-4*alpha/(h*N)
        return dict(T=q,index=i,v=str(v),w=str(w))

    real=[parameters(-1),parameters(7)]
    previous=C//2
    left=-previous//h
    cuts=[median(F(h*N*(previous+h*v),2*previous))[1] for v in (left,left+1)]
    v=round(F(-C,h))
    alpha,j=median(F(h*N*(C+h*v),2*C))
    w=C+(N-3)*v-round(F(4*C*alpha,h*N))
    return dict(width=N,bits=depth,real=real,cuts=cuts,integer=[v,w])


def sequence(r):
    check(12<=r<=15,"finite cases")
    return find(3*(1<<r)+4,(5*r+1)//2+4)
