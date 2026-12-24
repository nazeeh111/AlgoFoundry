"""Check a uniform tolerance certificate with integer and rational arithmetic.

Uses shifted falling factorials and signed coefficients. No imports from
the designer. Never enumerates the sites or the retained central band.
"""
from fractions import Fraction as F
from math import isqrt,lcm
from pathlib import Path
import argparse
import json
import re


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def limits(n,p,j,k):
    """Check the stated error budget, allowing either finite termination or a tail."""
    m,q=divmod(n,2)
    L=p+9
    check(k==min(m,isqrt(7*n*L//10)) and 0<=j<=k,"wrong band")
    # Ensure the proof cannot demand a loop proportional to the width.
    check(j<=16*L,"invalid degree")
    if j<k:
        check(j%2==0,"upper truncation must end on an even term")
        h=j+1
        num=den=1
        for b in range(h):
            num*=k*(k+q)-b*(b+q)
            den*=(b+1)*(m+q+1+b)
        check(num*16*(L+1)*(isqrt(L)+2)<=(den>>L) and
              k*(k+q)<=(h+1)*(m+q+h+1),"insufficient approximation")
    if m==k==j:
        return F(101,100),F(101,100)
    err=F(1,1<<(p+4))
    safe=F(101,100)*(1-err)/(1+err)
    wide=F(101,100)*(1+err)/(1-err)
    check(safe*(1-err)>=(F(101,100)-F(1,1<<p))*(1+err),"tolerance implication")
    return safe,wide


class Table:
    """Exact moments from sums of two adjacent falling factorials."""
    def __init__(self,n,K,J):
        self.n=n
        m,q=divmod(n,2)
        self.m,self.q=m,q
        self.lo,self.hi=m-K,n-m+K
        self.memo={}
        self.parts=[]
        z=2*lcm(*range(1,2*J+4))
        for j in reversed(range(J+1)):
            h=z if q else z//2
            d=2*j+1
            self.parts.append((h//d,h//(d+1),h//(d+2)))
            if j:
                z*=-j*(m+q+j)
        if J%2:
            z=-z
            self.parts=[tuple(-a for a in v) for v in self.parts]
        self.parts.reverse()
        self.unit=z

    def radial(self,h):
        if h<0:
            return (0,0,0)
        if h in self.memo:
            return self.memo[h]
        # At even n, the second translate omits k=0 when j=0.
        # Restore the missing half of the central atom.
        M=0 if self.q else self.unit//2
        A=B=0
        G=1
        for j,(c0,c1,c2) in enumerate(self.parts):
            if j>h:
                break
            for s in range(2-self.q):
                off=j+s
                v=G*(h+j+1 if s==0 else h-j)
                p0=c0*v
                v*=h-off
                p1=c1*v
                p2=c2*v*(h-off-1)
                M+=p0
                A+=off*p0+p1
                B+=off*off*p0+(2*off+1)*p1+p2
            G*=(h-j)*(h+j+1)
        self.memo[h]=M,A,B
        return M,A,B

    def linear(self,l,r):
        """Sum the three coefficient directions over a closed site interval."""
        check(self.lo<=l<=r<=self.hi and (r<1 or l>1),"invalid interval")
        n,m,q=self.n,self.m,self.q
        mass=one=two=0
        for a,b,offset,sign in ((l,min(m,r),m,-1),(max(m+1,l),r,m+q,1)):
            if b<a:
                continue
            i,j=sorted((sign*(a-offset),sign*(b-offset)))
            w,y,z=[v-u for v,u in zip(self.radial(j),self.radial(i-1))]
            mass+=w
            one+=offset*w+sign*y
            two+=offset**2*w+2*sign*offset*y+z
        check(mass>0,"zero weight")
        return ((n-1)*(two-(n+1)*one+n*mass),two-n*one,two-one)

    def spans(self,v,C,w):
        """Partition by sign of the quadratic, using monotone half intervals."""
        n=self.n
        den=lcm(v.denominator,w.denominator)
        v,w=int(v*den),int(w*den)
        a=(n-1)*v+C*den+w
        b=-(n*n-1)*v-n*C*den-w
        c=n*(n-1)*v
        def val(i):
            return (a*i+b)*i+c
        def monotone(l,r):
            sign=1 if val(l)<=val(r) else -1
            previous=l
            for target,label in ((0,-sign),(1,0)):
                low,high=previous,r+1
                while low<high:
                    i=(low+high)//2
                    if sign*val(i)<target:
                        low=i+1
                    else:
                        high=i
                if low>previous:
                    yield previous,low-1,label
                previous=low
            if previous<=r:
                yield previous,r,sign
        if self.lo==0:
            yield 0,0,(c>0)-(c<0)
        l,r=max(2,self.lo),self.hi
        j=-b//(2*a) if a else r
        if l<=j<r:
            yield from monotone(l,j)
            yield from monotone(j+1,r)
        else:
            yield from monotone(l,r)

    def price(self,v,C,w):
        s=t=u=0
        zeros=[]
        for a,b,sign in self.spans(v,C,w):
            if sign:
                x,y,z=self.linear(a,b)
                s+=sign*x
                t+=sign*y
                u+=sign*z
            else:
                check(b-a<2,"zero polynomial")
                for i in range(a,b+1):
                    zeros.append(self.linear(i,i))
        check(len(zeros)<=2,"too many zeros")
        return s*v+t*C+u*w,s,u,zeros

    def optimal(self,v,w):
        best,x,y,zeros=self.price(v,1,w)
        check(len(zeros)==2 and best>0,"need a real vertex")
        (a,_,b),(c,_,d)=zeros
        det=abs(a*d-b*c)
        check(det>0 and abs(c*y-d*x)<=det and abs(b*x-a*y)<=det,"real dual")
        return best

    def previous(self,C,cap,origin,sides):
        check(len(sides)==2,"both half-lines required")
        n=self.n
        start=(origin*C).__floor__()
        for side,x,direction in zip(sides,(start,start+1),(-1,1)):
            check(type(side) is list and len(side)>0,"missing median")
            for index,j in enumerate(side):
                check(type(j) is int and max(self.lo,2)<=j<=self.hi,"median position")
                w=F((n-j)*(j*C+(n-1)*(j-1)*x),j*(j-1))
                norm,_,s,zeros=self.price(x,C,w)
                check(abs(s)<=sum(abs(z) for _,_,z in zeros),"invalid median")
                if index+1==len(side):
                    check(norm>C*cap,"half-line not excluded")
                else:
                    check(norm<=C*cap,"unnecessary row")
                    for y in {w.__floor__(),w.__ceil__()}:
                        check(self.price(x,C,y)[0]>C*cap,"integer solution one bit earlier")
                x+=direction


def coordinate(text,n):
    """Designer vertices are intersections with denominators at most N^5."""
    check(type(text) is str and len(text)<=5+12*n.bit_length() and
          re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?",text),"invalid rational")
    a=F(text)
    check(a.denominator<=n**5 and abs(a.numerator)<=4*n**6,"coordinate range")
    return a


def verify(cert):
    n,p,a=cert["width"],cert["precision"],cert["upper"]
    K,terms=cert["radius"],cert["terms"]
    check(all(type(z) is int for z in (n,p,a,K,terms)) and n>=4 and p>=8 and
          0<=a<=min(2*n+10,3*n.bit_length()+11) and terms>0,"parameters")
    exact=cert["minimum"] is not None
    check(not exact or (type(cert["minimum"]) is int and cert["minimum"]==a),"minimum field")
    check(type(cert["real"]) is list and len(cert["real"])==2,"real pair")
    origin,second=[coordinate(t,n) for t in cert["real"]]
    check(type(cert["integer"]) is list and len(cert["integer"])==2,"integer pair")
    check(type(cert["medians"]) is list,"exclusion evidence")
    low,high=limits(n,p,terms-1,K)
    check(low!=high or exact,"zero-error certificates must report a minimum")
    table=Table(n,K,terms-1)
    R=table.optimal(origin,second)
    v,w=cert["integer"]
    check(type(v) is int and type(w) is int,"integral coordinates")
    C=1<<a
    check(table.price(v,C,w)[0]<=low*C*R,"upper formula fails")
    if a:
        table.previous(C//2,R*(high if exact else low),origin,cert["medians"])
    else:
        check(exact and cert["medians"]==[],"vacuous exclusion")
    return dict(width=n,upper=a,minimum=cert["minimum"],excluded_excess=
                str(F(1,100)-(0 if exact else F(1,1<<p))),prefixes=len(table.memo))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files",nargs="+",type=Path)
    ap.add_argument("--max-precision",type=int,default=256,
                    help="resource limit for the numeric precision p, adjustable for trusted proofs")
    opts=ap.parse_args()
    for f in opts.files:
        try:
            data=json.loads(f.read_bytes())
            check(type(data) is dict,"expected a JSON object")
            if "precision" in data:
                records=[data]
            else:
                check("p16" in data,"expected a certificate or a compressed study record")
                records=[data[t]["certificate"] for t in ("p16","p32") if t in data]
                check(all(d["width"]==data["width"] for d in records),"width mismatch")
            for record in records:
                check(type(record["precision"]) is int and record["precision"]<=opts.max_precision,
                      "precision exceeds the command-line work budget")
                print(json.dumps(verify(record)))
        except (OSError,TypeError,ValueError,KeyError,ArithmeticError,IndexError) as error:
            ap.error(f"{f}: {error}")
