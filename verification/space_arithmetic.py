"""Exact finite arithmetic for the dyadic space theorem. Standard library only.

For the lower construction the test requires STRICT growth at every
nontrivial equal-volume division of sides in dimensions 4 and higher.
Only coefficients of polynomials and binary ball sizes enter. No floating
point numbers, random choices, numerical solvers or empirical cutoffs.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import comb,prod

CUTOFF=30000


def check(condition, explanation):
    if not condition:
        raise ArithmeticError(explanation)


def optimum_partition(d):
    """Minimum product of (1 + 2**(size-1)) over the parts of d."""
    m,j=divmod(d,3)
    return (1,9,3)[j]*5**(m-int(j==1))


def partitions(n,largest=5):
    if not n:
        yield ()
    for k in range(1,1+min(n,largest)):
        for p in partitions(n-k,k):
            yield (k,*p)


def layers(stop):
    """Yield d, A, target size, last degree, lower volume and last-layer size."""
    r,v,z=1,1,2
    for d in range(3,stop):
        a=optimum_partition(d)
        h=(1<<(a.bit_length()-1))-1
        # With r fixed, sum_{i<r} binom(d,i) = 2v - binom(d-1,r-1).
        v=2*v-z*r//(d-r)
        z=z*d//(d-r)
        while v>=h:
            z=z*r//(d-r+1)
            v-=z
            r-=1
        while v+z<h:
            v+=z
            z=z*(d-r)//(r+1)
            r+=1
        check(0<v<h<=v+z and 1<=r<=d,("bad layer",d,r))
        yield d,a,h,r,v,z


@lru_cache(None)
def polynomial(parts):
    """Weights of the shrunken axes, grouped by number of high bits."""
    p=[1]
    for k in parts:
        n=1<<(k-1)
        p=[(n+1)*x+n*y for x,y in zip(p+[0],[0]+p)]
    return tuple(p)


def terminal(two,three,r):
    """Sum coefficients below r in (2+x)^two (3+2x)^three.

    The derivative satisfies
    (6+7x+2x^2)P' = (3 two + 4 three + 2(two+three)x)P.
    """
    last=0
    val=(1<<two)*3**three
    total=val
    for i in range(r-1):
        num=(3*two+4*three-7*i)*val+2*(two+three+1-i)*last
        val2,rem=divmod(num,6*(i+1))
        check(rem==0 and val2>=0,"polynomial division")
        last,val=val,val2
        total+=val
    return total


def profiles(d,r,v,z,h):
    """The at most 18 exceptional profiles at one dimension.

    rows[j] stores the corresponding (v,z) for d-j free axes. Removing
    another axis uses Pascal's identity in reverse.
    """
    taken=h-v
    degree=(r*taken+d-1)//d
    rows=[(v,z)]
    for n in range(d,max(0,d-10),-1):
        a,b=rows[-1]
        rows.append(((a+b*r//n)//2,b*(n-r)//n))

    def volumes(n):
        if n<r:
            return [sum(comb(n,j) for j in range(r-i)) for i in range(6)]
        volume,layer=rows[d-n]
        vals=[volume]
        for j in range(r,max(0,r-5),-1):
            layer=layer*j//(n-j+1)
            vals.append(vals[-1]-layer)
        return vals+[0]*(6-len(vals))

    cache={}
    for c in range(1,6):
        for ks in partitions(c):
            m=len(ks)
            n=d-c-m
            if n<0:
                continue
            if n not in cache:
                cache[n]=volumes(n)
            coef=polynomial(ks)
            floor=sum(x*y for x,y in zip(coef,cache[n]))
            if c==5:
                # Needed even if a different partition has been split to get here.
                yield ks,floor
                continue
            survivor,available=rows[c]
            keep=max(0,taken-c*degree,available-(z-taken))
            direct=floor+keep*coef[-1]
            numerator=(survivor+keep)*sum(coef)
            pairwise=(numerator+(1<<m)-1)//(1<<m)
            yield ks,max(direct,pairwise)


def finite():
    totals=Counter()
    hardest=None
    for d,a,h,r,v,z in layers(CUTOFF):
        if d==3:  # elementary separate example
            continue
        totals["dimensions"]+=1
        for ks,bound in profiles(d,r,v,z,h):
            check(bound>h,("profile",d,ks))
            totals["base_five" if sum(ks)==5 else "small"]+=1
            if hardest is None or bound*hardest[1]<hardest[0]*h:
                hardest=(bound,h,d,ks)
        if 1000*r>=227*d and ((a-h)<<(d//80))>a:
            totals["tail_bound"]+=1
        else:
            totals["direct_dimensions"]+=1
            for b in range(d//3+1):
                if (d-3*b)%2:
                    continue
                u=(d-3*b)//2
                if u+2*b<=5:
                    continue
                check(terminal(u,b,r)>h,("no singletons",d,u,b))
                totals["direct_profiles"]+=1
    check(totals["dimensions"]==CUTOFF-4,"dimension range")
    b,h,d,profile=hardest
    print("finite",dict(sorted(totals.items())))
    print("smallest exceptional ratio",F(b,h),"at",d,profile)


def logarithm(y,N=260):
    """Rational enclosure using the first N terms of twice atanh."""
    x=(F(y)-1)/(F(y)+1)
    check(0<x<1,"log input")
    left=2*sum(x**j/j for j in range(1,2*N,2))
    return left,left+2*x**(2*N+1)/((2*N+1)*(1-x*x))


def constants():
    l2,u2=logarithm(2)
    l3,u3=logarithm(3)
    l5,u5=logarithm(5)
    p=7590140195168605486833280646640048
    m=17623759763295832770930439737537101
    n=12030087584558597393771321957452238
    check(F(6,10**35)<p*l5/u2-m<=p*u5/l2-m<F(7,10**35),"multiplier on log 5")
    check(F(47,100)<p*l3/u2-n<=p*u3/l2-n<F(48,100),"multiplier on log 3")
    check(p<10**34 and l2>F(2,3) and u5<2,"logarithm sizes")

    def entropy(x,k):
        return x*logarithm(1/x,80)[k]+(1-x)*logarithm(1/(1-x),80)[k]
    check(entropy(F(227,1000),1)<l5/3-F(1,2000),"lower cutoff")
    check(entropy(F(2289,10000),0)>u5/3+F(1,1000),"upper cutoff")
    check(F(1,18)-F(227,1000)*logarithm(F(4,3),30)[0]+u2/80<0,"exponential tail")
    print("logarithm, entropy and exponential bounds verified")

    lower=F(292,1000)
    q=F(23,100)
    check(F(229,1000)*CUTOFF/(CUTOFF-10)<q,"conditional probability")
    ratio=F(6810-6,23190+7)
    mass=sum(ratio**j for j in range(7))
    check(1-1/mass>lower,"mass ratio")
    for c in (1,2,3):
        check((1-c*q)*F(3,2)**c>1,"small degree bound")
    bounds={}
    for c in (4,5):
        values=[]
        for parts in partitions(c):
            w=[2**(i-1) for i in parts]
            a=(1-q)**c*prod(n+1-q for n in w)
            b=(1-4*q)*prod(w) if c==4 else 0
            check(a>=b and (c!=4 or 4*prod(w)<=32),"interpolation")
            values.append(lower*a+(1-lower)*b)
        bounds[c]=min(values)
        check(bounds[c]>F(1004 if c==4 else 1044,1000),"terminal small margin")
    print("minimum rational bounds for four and five collapses",bounds[4],bounds[5])


if __name__=="__main__":
    constants()
    finite()
