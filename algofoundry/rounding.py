"""A single proposal by conditional rounding of the noise-budget centroid.

All chart decisions that determine a rounded integer are rational. Only
the priority among the remaining coefficients uses floating point.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from math import lcm,gcd,log,sqrt,log1p,isfinite
from .round_space import rays
from .scan import check


@dataclass(frozen=True)
class Frame:
    mean:tuple            # integer numerators of the conditional means
    cov:tuple             # common integer factor times conditional covariance
    den:int               # denominator for the mean
    scale:int             # multiply den by this for covariance
    pivot:int             # previous leading minor in fraction-free elimination
    labels:tuple          # available coordinate indices in ascending order

    def at_gain(self,gain):
        check(type(gain) is int and gain>0 and self.pivot==1,"invalid starting frame")
        return Frame(tuple(v*gain for v in self.mean),
                     tuple(tuple(x*gain*gain for x in row) for row in self.cov),
                     self.den,self.scale,1,self.labels)

    def rounded(self):
        return tuple(nearest(z,self.den) for z in self.mean)

    def take(self,j):
        t=nearest(self.mean[j],self.den)
        left=tuple(i for i in range(len(self.mean)) if i!=j)
        pivot=self.cov[j][j]
        check(pivot>0,"nonpositive pivot")
        diff=t*self.den-self.mean[j]
        m=tuple((self.mean[i]*pivot+self.cov[i][j]*diff)//self.pivot for i in left)
        K=tuple(tuple((self.cov[i][k]*pivot-self.cov[i][j]*self.cov[j][k])//self.pivot
                      for k in left) for i in left)
        return t,Frame(m,K,(self.den//self.pivot)*pivot,self.scale,pivot,
                       tuple(self.labels[i] for i in left))

    def continuous(self):
        # Features see centered phases. Large integer translations are
        # removed exactly before forming any floating point quotient.
        d=self.den
        offsets=tuple((nearest(z,d)*d-z)/d for z in self.mean)
        scale=d*self.scale
        V=tuple(tuple(a/scale for a in row) for row in self.cov)
        return offsets,V


def nearest(z,d):
    # Nearest integer with ties toward even, including negative z.
    n,r=divmod(z,d)
    return n+int(2*r>d or (2*r==d and n%2))


def frame(opt):
    """Uniform mean and covariance on the hull of the incident rays."""
    spec=opt.spec
    s=spec.size
    step=rays(opt)
    extras=lcm(*(q.denominator for _,a,b,_ in step for q in (a,b)))
    den=opt.denominator*extras
    x=tuple(t*extras for t in opt.coords)
    vs=[tuple(v*(q.numerator*(extras//q.denominator)) for v in col)
        for _,a,b,col in step for q in (a,b)]
    # Cancel common factors before computing second moments.
    g=gcd(den,*x,*(v for u in vs for v in u))
    den//=g
    x=tuple(v//g for v in x)
    axes=tuple(tuple(z//g for z in row) for row in zip(*vs))
    delta=tuple(map(sum,axes))
    K=tuple(tuple((s+1)*sum(a*b for a,b in zip(r,t))-u*v for t,v in zip(axes,delta))
            for r,u in zip(axes,delta))
    m=tuple((s+1)*a+b for a,b in zip(x,delta))
    return Frame(m,K,den*(s+1),den*(s+1)*(s+2),1,tuple(range(s)))


def energies(offsets,V):
    """Analytic two-coordinate discrepancy under each order.

    These scalar estimates do not materialize a numerator or evaluate its
    signal norm. The last pair can encode both candidate roundings.
    """
    size=len(offsets)
    risk=[d*d/V[j][j] for j,d in enumerate(offsets)]
    E=[[0.]*size for _ in range(size)]
    for j,delta in enumerate(offsets):
        for i,b in enumerate(offsets):
            if i==j:
                continue
            u=V[i][j]/V[j][j]
            residual=b-u*delta
            variance=V[i][i]-u*V[j][i]
            # Tiny negative variance from floating-point cancellation
            # changes priority features only. The state remains exact.
            E[j][i]=risk[j]+(residual-round(residual))**2/max(variance,1.e-22)
    return risk,E


BASE=("log_sd","relative_sd","squared_phase","risk","relative_risk",
      "elasticity","size","original_position","tightest","most_exposed")
COUPLING=("max_correlation","mean_correlation","mean_jump","peak_jump",
          "mean_contraction","large_contractions","shift_toward_center",
          "worst_pull","best_pull","mean_alignment")
PAIRS=("mean_penalty","peak_penalty","mean_saving","peak_saving",
       "vote","frequency","quadratic_vote","mean_pair","worst_pair","isolated_risk")
FEATURES=BASE+COUPLING+PAIRS


def features(current):
    """One comparison per directed pair of currently available entries."""
    offset,V=current.continuous()
    size=len(offset)
    risk,E=energies(offset,V)
    sd=[sqrt(v[j]) for j,v in enumerate(V)]
    high=max(risk)
    low=min(sd)
    choices=[]
    for j,d in enumerate(offset):
        row=[log(sd[j])/3.,log(sd[j]/low),4*d*d,log1p(risk[j]),
             risk[j]/max(high,1.e-12),abs(d),size/8.,current.labels[j]/8.,
             float(sd[j]==low),float(risk[j]==high)]
        n=size-1
        corr=[]
        move=[]
        pull=[]
        contraction=[]
        align=[]
        bets=[]
        energy=[]
        for i,e in enumerate(offset):
            if i==j:
                continue
            r=V[i][j]/(sd[i]*sd[j])
            corr.append(abs(r))
            shift=d*V[i][j]/V[j][j]
            move.append(min(3.,abs(shift)))
            diff=abs(e)-abs(e-shift)
            pull.append(max(-3.,diff))
            align.append(r*d*e)
            contraction.append(-log(max(1.e-12,1.-r*r))/2)
            bets.append(log1p(E[j][i])-log1p(E[i][j]))
            energy.append(log1p(E[j][i]))
        row.extend([max(corr),sum(corr)/n,sum(move)/n,max(move),
              sum(contraction)/n,sum(x>.25 for x in contraction)/n,
              sum(pull)/n,min(pull),max(pull),sum(align)*4/n])
        row.extend([sum(max(z,0.) for z in bets)/n,max(0.,max(bets)),
              sum(max(-z,0.) for z in bets)/n,max(0.,-min(bets)),
              sum(1 if z< -1.e-9 else -1 if z>1.e-9 else 0 for z in bets)/n,
              sum(abs(z)>1.e-9 for z in bets)/n,sum(z*abs(z) for z in bets)/n,
              sum(energy)/n,max(energy),min(energy)-log1p(risk[j])])
        check(len(row)==len(FEATURES) and all(map(isfinite,row)),"nonfinite row")
        choices.append([round(min(20.,max(-20.,a)),7) for a in row])
    return choices


FIXED=("first","smallest","largest","easiest","exposed","tournament","penalty",
       "worst","minimax","mean")


def choose(state,actor):
    count=len(state.mean)
    if count==1 or actor=="first":
        return 0
    ids=range(count)
    if actor in ("smallest","largest"):
        return (min if actor=="smallest" else max)(ids,key=lambda j:state.cov[j][j])
    if callable(actor):
        j=actor(features(state))
        check(j in ids,"invalid rounding order")
        return int(j)
    offset,V=state.continuous()
    risk,E=energies(offset,V)
    def score(j):
        if actor=="easiest":
            return risk[j]
        if actor=="exposed":
            return -risk[j]
        delta=[E[j][i]-E[i][j] for i in ids if i!=j]
        if actor=="tournament":
            return sum(int(x>1.e-9)-int(x< -1.e-9) for x in delta)
        if actor=="penalty":
            return sum(max(0.,z) for z in delta)
        if actor=="worst":
            return max(0.,max(delta))
        if actor=="minimax":
            return max(E[j])
        if actor=="mean":
            return sum(E[j])
        raise ValueError("unknown rounding policy")
    return min(ids,key=lambda j:(round(score(j),8),state.cov[j][j]))


def generate(current,actor):
    """One sequence, no retries. No access to the signal or its noise bound."""
    coords=[0]*len(current.labels)
    order=[]
    while current.labels:
        j=choose(current,actor)
        i=current.labels[j]
        order.append(i)
        coords[i],current=current.take(j)
    return tuple(coords),tuple(order)


def proposal(opt,base,gain,actor):
    state=base.at_gain(gain)
    coords,order=generate(state,actor)
    x=opt.spec.construct(coords,gain)
    cost=opt.spec.test(x,gain)
    return dict(order=order,coords=coords,x=x,cost=cost,success=cost<=opt.limit*gain)
