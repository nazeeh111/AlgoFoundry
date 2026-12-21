"""Certified feedback rounding from the incident rays of a real filter.

The envelope is a sufficient condition on the gain, independent of the
integer phases. Its optimum is for a specified rectangular error bound.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations
from math import lcm,prod
from .round_space import rays
from .scan import check


def bits(required,squared=False):
    check(required>0,"nonpositive requirement")
    step=2 if squared else 1
    a=max(0,(required.numerator.bit_length()-required.denominator.bit_length())//step)
    while 1<<(step*a)<required:
        a+=1
    return a


def scalar(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


@dataclass(frozen=True)
class Map:
    order:tuple
    lifts:tuple
    required:F
    radii:tuple


@dataclass
class Envelope:
    opt:object
    a:tuple
    b:tuple
    forward:tuple
    reverse:tuple
    prices:tuple

    @classmethod
    def from_optimum(cls,opt):
        active=rays(opt)
        a=tuple(-lo for _,lo,hi,d in active)
        b=tuple(hi for _,lo,hi,d in active)
        forward=tuple(tuple(col[i] for col in opt.spec.columns) for i,_,_,_ in active)
        reverse=tuple(tuple(F(v,opt.denominator) for v in d) for _,lo,hi,d in active)
        for i,u in enumerate(forward):
            for j,v in enumerate(reverse):
                check(scalar(u,v)==int(i==j),"wrong ray coordinates")
        return cls(opt,a,b,forward,reverse,tuple(1/(x+y) for x,y in zip(a,b)))

    def triangle(self):
        budget=self.opt.limit-self.opt.real
        return F(sum(self.opt.spec.norm(c) for c in self.opt.spec.columns),2*budget)

    def every_squared(self):
        """Squared gain sufficient for all orderings of the conditional method."""
        s=len(self.a)
        d=[x-y for x,y in zip(self.b,self.a)]
        diag=[1/(x*x+y*y) for x,y in zip(self.b,self.a)]
        factor=s+1-sum(x*x*y for x,y in zip(d,diag))
        check(factor>1,"nonpositive rank-one denominator")
        correction=[x*y for x,y in zip(d,diag)]
        trace=sum(y*scalar(v,v) for v,y in zip(self.forward,diag))
        trace+=sum(scalar(c,correction)**2 for c in zip(*self.forward))/factor
        return trace*s*(s+1)/4

    def assemble(self,order,lifts):
        s=len(self.a)
        check(sorted(order)==list(range(s)) and len(lifts)==s,"order")
        for i,(pivot,column) in enumerate(zip(order,lifts)):
            check(column[pivot]==1 and all(column[j]==0 for j in order[:i]),"noncausal correction")
        radii=tuple(sum(abs(scalar(row,c)) for c in lifts)*F(1,2) for row in self.forward)
        required=2*scalar(self.prices,radii)
        return Map(tuple(order),tuple(lifts),required,radii)

    def independent(self):
        s=len(self.a)
        return self.assemble(range(s),[tuple(F(i==j) for i in range(s)) for j in range(s)])

    def optimal(self):
        """Shared minors price all possible linear feedback directions.

        An extremal direction with r free coordinates vanishes in r-1
        chosen inactive rows. For each such choice the same numerator
        serves every possible next pivot. Denominators are signed minors.
        """
        H=self.forward
        s=len(H)
        scale=lcm(*(p.denominator for p in self.prices))
        weights=tuple(int(x*scale) for x in self.prices)
        subsets=[[sum(1<<i for i in row) for row in combinations(range(s),r)] for r in range(s+1)]
        entries={m:tuple(i for i in range(s) if m>>i&1) for masks in subsets for m in masks}
        minors={(0,0):1}
        best={0:F(0)}
        choice={}
        count=0
        whole=(1<<s)-1
        for r in range(1,s+1):
            for free in subsets[r]:
                js=entries[free]
                main=js[0]
                tail=free^(1<<main)
                for rows in subsets[r]:
                    v=0
                    for h,i in enumerate(entries[rows]):
                        u=H[i][main]*minors[rows^(1<<i),tail]
                        v+=(-u if h%2 else u)
                    minors[rows,free]=v
                prices={}
                for omit in subsets[r-1]:
                    value=sum(weights[i]*abs(minors[omit|(1<<i),free]) for i in entries[whole^omit])
                    if not value:
                        continue
                    for j in js:
                        pivot=abs(minors[omit,free^(1<<j)])
                        if not pivot:
                            continue
                        count+=1
                        curr=prices.get(j)
                        if curr is None or value*curr[1]<curr[0]*pivot:
                            prices[j]=(value,pivot,omit)
                check(len(prices)==r,"missing pivot")
                costs=[(best[free^(1<<j)]+F(prices[j][0],prices[j][1]),j,prices[j][2]) for j in js]
                best[free],j,omit=min(costs)
                choice[free]=j,omit
        free=whole
        order=[]
        lifts=[]
        while free:
            j,omit=choice[free]
            v=[0]*s
            for h,i in enumerate(entries[free]):
                v[i]=(-1)**h*minors[omit,free^(1<<i)]
            lifts.append(tuple(F(z,v[j]) for z in v))
            order.append(j)
            free^=1<<j
        plan=self.assemble(order,lifts)
        check(plan.required==best[whole]/scale,"feedback table did not attain its bound")
        power=prod(self.prices)*abs(minors[whole,whole])*s**s
        check(power<=plan.required**s,"determinant lower bound")
        return plan,dict(lower_power=power,entries=len(minors),directions=count)

    def apply(self,plan,C,translate=True):
        check(type(C) is int and C>0,"positive integral gain")
        m=[F(C*x,self.opt.denominator) for x in self.opt.coords]
        if translate:
            for r,a,b,move in zip(plan.radii,self.a,self.b,self.reverse,strict=True):
                delta=r*(b-a)/(a+b)
                m=[v+delta*t for v,t in zip(m,move)]
        for j,move in zip(plan.order,plan.lifts):
            delta=round(m[j])-m[j]
            m=[v+delta*t for v,t in zip(m,move)]
        check(all(x.denominator==1 for x in m),"incomplete rounding")
        coords=tuple(map(int,m))
        x=self.opt.spec.construct(coords,C)
        cost=self.opt.spec.test(x,C)
        works=cost<=C*self.opt.limit
        check(works or C<(plan.required if translate else self.triangle()) or
              (not translate and plan!=self.independent()),"violated sufficient condition")
        return dict(coords=coords,x=x,cost=cost,success=works)


def bias(env,plan):
    """Displacement from the real optimum, in numerator coordinates."""
    delta=[r*(b-a)/(b+a) for r,a,b in zip(plan.radii,env.a,env.b,strict=True)]
    return tuple(scalar(col,delta) for col in zip(*env.reverse))


def corner_depth(env,plan,translate=True):
    """Tighten a sufficient dyadic depth by retaining the joint error cube.

    The response is affine in the rounding errors. The noise norm is
    convex, so checking 2**s corners suffices. A violating corner need
    not be attainable by actual sequential rounding.
    """
    opt=env.opt
    s=len(env.a)
    if translate:
        upper=bits(plan.required)
        center=bias(env,plan)
    else:
        check(plan==env.independent(),"ordinary triangle requires direct rounding")
        upper=bits(env.triangle())
        center=(0,)*s
    # Use one common integer scale for all possible gain/error combinations.
    offset=[c-sum(col)*F(1,2) for c,col in zip(center,zip(*plan.lifts))]
    slopes=[F(v,opt.denominator) for v in opt.row]
    scale=lcm(opt.denominator,opt.limit.denominator,*(z.denominator for z in offset),
              *(z.denominator for v in plan.lifts for z in v))
    base=[int(scale*x) for x in slopes]
    cap=int(scale*opt.limit)
    def image(u):
        h=[int(scale*v) for v in u]
        return [scalar(c,h) for c in zip(*opt.spec.columns)]
    y=image(offset)
    steps=[image(c) for c in plan.lifts]
    current=0
    trace=[]
    # The noise divided by C increases along a ray in 1/C because the
    # starting point is the real minimizer. Keep only the running maximum.
    for t in range(1<<s):
        mask=t^(t>>1)
        if t:
            j=(t&-t).bit_length()-1
            sign=1 if mask>>j&1 else -1
            y=[a+sign*b for a,b in zip(y,steps[j])]
        while sum(w*abs((b<<current)+v) for w,b,v in zip(opt.spec.weights,base,y))>cap<<current:
            trace.append(mask)
            current+=1
            check(current<=upper,"corner violates the sufficient guarantee")
    return current,trace
