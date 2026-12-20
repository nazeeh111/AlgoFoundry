"""Construct integer differentiation formulas from cyclic population profiles.

All decisions about validity, gain and norm are made in exact arithmetic.
"""
from collections import Counter
from itertools import combinations,combinations_with_replacement
from math import comb,isqrt,prod
from .scan import check


def require_prime(p):
    check(type(p) is int and p>=2 and all(p%d for d in range(2,isqrt(p)+1)),"prime required")


def fold(x,p):
    return [sum(x[j::p]) for j in range(p)]


def norm(x):
    return sum(map(abs,x))


def lower_three(k):
    check(k>0,"order")
    return 2*3**(k//2) if k%2 else 4*3**(k//2-1)


def least(p,d,max_g=None):
    """Find a minimum folded profile. Complexity depends on p and d, not k."""
    require_prime(p)
    check(1<=d<p,"residue order")
    if d==p-1:
        return [1]*(p-1)+[1-p]
    for g in range(d,1+min(max_g or (1<<(d-1)),1<<(d-1))):
        seen={}
        for population in combinations_with_replacement(range(p),g):
            moments=tuple(sum(comb(i,j) for i in population)%p for j in range(1,d+1))
            old=seen.setdefault(moments[:-1],(moments[-1],population))
            if old[0]!=moments[-1]:
                return [population.count(i)-old[1].count(i) for i in range(p)]
    raise ValueError("population budget exhausted")


def times_step(x,d):
    return [a-b for a,b in zip(x+[0]*d,[0]*d+x)]


def lift(y,d):
    p=len(y)
    require_prime(p)
    check(1<=d<p and sum(y)==0,"fold at one")
    x=list(y)
    correction=[-1]+[0]*(p-1)+[1]
    for j in range(1,d):
        a=(-1)**j*sum(comb(i,j)*v for i,v in enumerate(x))
        check(a%p==0,"incorrect lower moment")
        x=x+[0]*(len(correction)-len(x))
        x=[u+(a//p)*v for u,v in zip(x,correction)]
        correction=times_step(correction,1)
    check(fold(x,p)==list(y) and sum(comb(i,d)*v for i,v in enumerate(x))%p!=0,
          "leading moment lost")
    while not x[-1]:
        x.pop()
    return x


def averaged(p):
    require_prime(p)
    c=list(range(1,p+1))+list(range(p-1,0,-1))
    return Counter({j:sum(a*b for a,b in zip(c,c[j:])) for j in range(1,len(c)) if j%p})


def signed_lifts(p):
    require_prime(p)
    check(p>2,"odd p")
    h=p//2
    rows=[list(range(p))]
    for j in range(1,h+1):
        a,b=divmod(-j*(j+1)//2,h)
        for x,c in ((a,h),(b,1)):
            row=list(range(p))
            row[h]+=x*p
            row[h-j]+=c*p
            rows.append(row)
    return rows


def slopes(p,intercepts):
    require_prime(p)
    check(len(intercepts)==p and all(type(v) is int and 0<=v<p for v in intercepts),"intercepts")
    return [[(a*i+b)%p+((1-a)*i-b)%p for i in range(p)] for a,b in enumerate(intercepts)]


def curvature(rows,p):
    return [sum((a[i]-a[(i+t)%p])**2 for a in rows for i in range(p))
            for t in range(1,1+p//2)]


def verify_lifts(rows,p,compact=False):
    require_prime(p)
    check(p>2 and all(len(a)==p and all(type(x) is int and x%p==i for i,x in enumerate(a))
                       for a in rows),"residue representatives")
    spans=[max(a)-min(a) for a in rows]
    check(spans and min(spans)==p-1,"no consecutive lift")
    if compact:
        check(len(rows)==p and all(0<=x<=2*p-2 for a in rows for x in a),"not compact")
    increments=curvature(rows,p)
    check(len(set(increments))==1,"unequal curvature")
    return Counter(abs(x-y) for a in rows for x,y in combinations(a,2))


def peak_moments(p,powers):
    """Local tests only. The global maximum requires determinant provenance."""
    require_prime(p)
    check(p>2 and powers and all(type(d) is int and d>0 and d%p and type(e) is int and e>0
                                 for d,e in powers.items()),"step domain")
    groups=[]
    for t in range(1,p//2+1):
        pairs=[(d if d%p==t else -d,v) for d,v in powers.items() if d%p in (t,p-t)]
        groups.append([sum(v*d**j for d,v in pairs) for j in range(3)])
    check(len({tuple(vec) for vec in groups})==1 and groups[0][1]==0,"peak data")
    return dict(order=sum(powers.values()),span=sum(d*e for d,e in powers.items()),
                peak_moments=groups[0],largest=max(powers))


def factors(p,k,rows=None):
    """Return prefactor J, step multiplicities and exact lower bound.

    Fix the same block for the entire sequence in the asymptotic theorem.
    """
    require_prime(p)
    check(type(k) is int and k>=1,"order")
    if p==2:
        return [1],Counter({1:k}),2**k
    t,d=divmod(k-1,p-1)
    d+=1
    y=least(p,d)
    block=averaged(p) if rows is None else verify_lifts(rows,p)
    data=peak_moments(p,block)
    n=data["peak_moments"][0]
    check(2*data["order"]==n*(p-1),"mismatched block")
    m,b=divmod(t,n)
    steps=Counter({j:b for j in range(1,p)}) if b else Counter()
    if m:
        steps.update({j:2*m*e for j,e in block.items()})
    return lift(y,d),steps,norm(y)*p**t


def coefficients(powers):
    """Generate a product via S P' = R P, using small integer multipliers."""
    s=[1]
    r=[]
    for d,e in sorted(powers.items()):
        check(d>0 and e>0,"positive powers required")
        r=times_step(r,d)
        for i,a in enumerate(s):
            r[i+d-1]-=a*e*d
        s=times_step(s,d)
    degree=sum(d*e for d,e in powers.items())
    kept=[(j,a,r[j-1]+j*a) for j,a in enumerate(s[1:],1) if a or r[j-1]]
    out=[1]
    for n in range(1,degree//2+1):
        v=sum((b-n*a)*out[n-j] for j,a,b in kept if j<=n)
        c,rem=divmod(v,n)
        check(not rem,"fractional coefficient")
        out.append(c)
    sign=(-1)**sum(powers.values())
    return out+[sign*out[degree-i] for i in range(len(out),degree+1)]


def generate(p,k,rows=None):
    prefix,steps,lower=factors(p,k,rows)
    v=coefficients(steps)
    out=[0]*(len(v)+len(prefix)-1)
    for j,a in enumerate(prefix):
        if a:
            for i,b in enumerate(v):
                out[i+j]+=a*b
    d=k-sum(steps.values())
    lead=(-1)**d*sum(a*comb(i,d) for i,a in enumerate(prefix))
    gain=lead*prod(j**e for j,e in steps.items())
    check(gain%p and norm(out)>=lower==norm(fold(out,p)),"invalid norm or gain")
    return dict(coefficients=out if gain>0 else [-a for a in out],
                norm=norm(out),lower=lower,gain=abs(gain))
