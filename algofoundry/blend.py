"""Learn one universally valid lower and one upper linear rule.

Coverage is measured on actual training observations. The guarantee of
no incorrect decisions follows from the coefficients and holds off data.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from math import lcm

from .convex import primitive,require,SENSORS
from .decision_laws import integer_mass,maximin
from .ledger import minimum_cover
from .screen import canonical,evidence


def normalized(side):
    """Return all extreme bounds at a common scale on the unknown price."""
    require(side in (-1,1),"invalid side")
    rows=[r for r in canonical() if r[-1]*side>0]
    u=lcm(*(abs(r[-1]) for r in rows))
    return tuple(tuple(v*(u//abs(r[-1])) for v in r) for r in rows)


def mixture(rows,w):
    require(all(type(a) is int and a>=0 for a in w) and sum(w)>0,"invalid mixture")
    return primitive(tuple(sum(x*y for x,y in zip(col,w,strict=True))
                         for col in zip(*rows,strict=True)))


@dataclass(frozen=True)
class Blend:
    weights: tuple[tuple[int,...],tuple[int,...]]

    def __post_init__(self):
        require(len(self.weights)==2,"expected two distributions")
        object.__setattr__(self,"rows",tuple(mixture(normalized(s),w)
                                      for s,w in zip((1,-1),self.weights,strict=True)))

    def evaluate(self,record):
        for i,row in enumerate(self.rows,1):
            if evidence(row,record):
                return row[-1]<0,i
        return None,len(self.rows)

    def export(self):
        return dict(target=100,probes=SENSORS,weights=self.weights,coefficients=self.rows)

    @classmethod
    def load(cls,row):
        require(set(row)=={"probes","target","weights","coefficients"} and
                row["target"]==100 and tuple(map(tuple,row["probes"]))==SENSORS,"wrong inputs")
        obj=cls(tuple(tuple(w) for w in row["weights"]))
        require(tuple(map(tuple,row["coefficients"]))==obj.rows,"changed proof coefficients")
        return obj


def inner(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def max_cover(n,gains):
    """Find a nonnegative mixture that strictly covers most constraints.

    The finite game separates simultaneous strict satisfaction from
    a nonnegative conflict. An exact hitting set pays for deletions.
    Both loops can require exponentially many iterations.
    """
    forced=[k for k,g in gains.items() if max(g)<=0]
    active={k:v for k,v in gains.items() if max(v)>0 and min(v)<=0}
    conflicts=[]
    necessary=[]
    spent=0
    width={k:max(map(abs,v)) for k,v in active.items()}
    while True:
        missed=minimum_cover(necessary)
        # Use a subset of rows in the finite game. A violated row is
        # a counterexample to the proposed weights, even before we
        # have enough rows to prove that no single rule can work.
        offered=[]
        w=(1,)*n
        while True:
            failing=[k for k,v in active.items() if k not in missed and inner(v,w)<=0]
            if not failing:
                break
            def gap(k):
                return F(inner(active[k],w),width[k])
            i=min(failing,key=lambda k:(gap(k),k))
            require(i not in offered,"repeated counterexample")
            offered.append(i)
            value,w,cert,pivots=maximin([[-v for v in active[k]] for k in offered],
                                        [width[k] for k in offered])
            spent+=pivots
            if value>=0:
                terms=integer_mass([F(a,width[k]) for a,k in zip(cert,offered,strict=True)])
                con=[(k,a) for k,a in zip(offered,terms,strict=True) if a]
                require(all(sum(a*active[k][j] for k,a in con)<=0 for j in range(n)),
                        "unproved conflict")
                conflicts.append(con)
                necessary.append((1,{k:1 for k,a in con}))
                break
        if not failing:
            break
    # Reduce coefficient sizes without weakening strict training coverage.
    # Power-of-two denominators converge to the rational feasible point.
    if active:
        unit=1
        while unit<sum(w):
            approx=tuple(round(F(a*unit,sum(w))) for a in w)
            if sum(approx) and all(k in missed or inner(v,approx)>0 for k,v in active.items()):
                w=approx
                break
            unit*=2
    w=primitive(w)
    wrong={k for k,v in gains.items() if inner(v,w)<=0}
    require(wrong==set(forced)|missed,"suboptimal cover or coefficient reduction")
    return w,dict(forced=forced,missed=sorted(missed),conflicts=conflicts,
                  pivots=spent,examples=len(gains),contested=len(active),unresolved=len(wrong))


def learn(experience):
    weights=[]
    details=[]
    for s in (1,-1):
        coefficients=normalized(s)
        gains={}
        for i,(item,price) in enumerate(experience):
            if (price<=item.limit)!=(s<0):
                continue
            edge=item.unit*(item.limit+int(s<0))
            v=(*item.values,edge)
            g=tuple(-inner(row,v) for row in coefficients)
            gains[i]=primitive(g) if any(g) else g
        w,report=max_cover(len(coefficients),gains)
        weights.append(w)
        details.append(report)
    model=Blend(tuple(weights))
    for obs,price in experience:
        out,_=model.evaluate(obs)
        require(out is None or out==(price<=obs.limit),"unsafe training decision")
    return model,details
