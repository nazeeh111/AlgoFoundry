"""Construct alternative convex cost curves at a specified integer price.

This is used for lower bounds in the measurement model only. Altering
these independent response curves need not preserve the original filter.
"""
from fractions import Fraction as F
from math import lcm
from .convex import SENSORS,remove,require


def integer(row):
    unit=lcm(*(v.denominator for v in row))
    return tuple(int(v*unit) for v in row)


def feasible(rows,n):
    """Eliminate free heights and back substitute an exact rational point."""
    system={integer(r) for r in rows}
    active=set(range(n))
    trace=[]
    while active:
        def score(i):
            return sum(r[i]>0 for r in system)*sum(r[i]<0 for r in system)
        j=min(sorted(active),key=score)
        active.remove(j)
        above=[r for r in system if r[j]>0]
        below=[r for r in system if r[j]<0]
        trace.append((j,above,below))
        system={r for r in system if r[j]==0}
        for u in above:
            for v in below:
                if all(a*v[j]==b*u[j] for a,b in zip(u,v,strict=True)):
                    continue
                system.add(remove(u,v,j))
    require(all(r[-1]>=0 for r in system),"infeasible response")
    x=[F(0)]*n+[F(1)]
    for j,above,below in reversed(trace):
        def limit(r):
            return -sum(a*b for a,b in zip(r,x,strict=True))/r[j]
        low=max(map(limit,above),default=None)
        high=min(map(limit,below),default=None)
        if low is not None and high is not None:
            require(low<=high,"empty interval")
            x[j]=(low+high)/2
        else:
            x[j]=low if low is not None else high if high is not None else F(0)
    require(all(sum(a*b for a,b in zip(r,x,strict=True))>=0 for r in rows),"failed back substitution")
    return x


def alternate(measured,target,minimum):
    """Keep every average fixed and interpolate by a sum of absolute values.

    Locations for the observations and knots are integers in hundredths
    of the final displacement. Heights and target are in raw price units.
    """
    known={100:F(target)}
    pairs={}
    for (a,b),v in zip(SENSORS,measured,strict=True):
        if a==b:
            known[a]=v
        else:
            pairs[a,b]=2*v
    free=[]
    for (a,b),v in pairs.items():
        if b in known:
            known[a]=v-known[b]
        else:
            free.append((a,b,v))
    n=len(free)
    def expression(i,factor,z):
        return [factor*int(i==j) for j in range(n)]+[F(z)]
    affine={k:expression(None,0,v) for k,v in known.items()}
    for j,(a,b,w) in enumerate(free):
        affine[a]=expression(j,1,0)
        affine[b]=expression(j,-1,w)
    t=sorted(affine)
    def linear(*terms):
        values=[(F(a),affine[k]) for a,k in terms]
        return [sum(w*v[i] for w,v in values) for i in range(n+1)]
    constraints=[v[:-1]+[v[-1]-minimum] for v in affine.values()]
    for a,b,c in zip(t,t[1:],t[2:]):
        constraints.append(linear((c-b,a),(a-c,b),(b-a,c)))
    # Nonnegative endpoint masses when interpolating by sum_i m_i |t-t_i|.
    a,b,c,d=t[0],t[1],t[-2],t[-1]
    constraints.extend([linear((b-a,a),(b-a,d),(d-a,b),(a-d,a)),
                        linear((d-c,a),(d-c,d),(a-d,d),(d-a,c))])
    x=feasible(constraints,n)
    y=[sum(a*b for a,b in zip(affine[k],x,strict=True)) for k in t]
    slopes=[(v-u)/(b-a) for u,v,a,b in zip(y,y[1:],t,t[1:])]
    mass=(y[0]+y[-1])/(t[-1]-t[0])
    slopes=[-mass,*slopes,mass]
    w=[(v-u)/2 for u,v in zip(slopes,slopes[1:])]
    require(min(w)>=0 and min(y)>=minimum,"invalid absolute interpolation")
    require(all(sum(v*abs(k-j) for v,j in zip(w,t,strict=True))==z for k,z in zip(t,y,strict=True)),
            "wrong absolute representation")
    return [[k,str(a)] for k,a in zip(t,w,strict=True) if a]
