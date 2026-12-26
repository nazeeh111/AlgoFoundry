"""Train and apply sparse, provably safe readouts for integer filter costs."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import gcd

from .convex import SENSORS,SMALL,compile_bounds,readings,require
from .rounding import nearest


@dataclass(frozen=True,slots=True)
class Input:
    # Measurements are integers in units of 1/unit. Limit is the largest
    # accepted integer price. The target price is intentionally absent.
    values: tuple[int,...]
    unit: int
    limit: int

    def __post_init__(self):
        require(type(self.unit) is int and self.unit>0 and type(self.limit) is int,
                "invalid scale")
        require(len(self.values)==len(SENSORS) and all(type(v) is int for v in self.values),
                "invalid measurement vector")


def measure(task,path):
    """Evaluate the fractional costs. No finished coefficient row is built."""
    require(len(path)==task.h and all(type(c) is int and c in (0,1) for c in path),"binary path")
    spec=task.opt.spec
    # Condition the mean one prefix at a time, using integer arithmetic.
    # Do not access the terminal oracle or any completed filter cache.
    state,steps=task.schedule
    z=[task.gain*t for t in spec.base]
    for item,c in zip(steps[:-1],path,strict=True):
        v=item.options(state)[c]
        z=[u+v*y for u,y in zip(z,spec.columns[item.label],strict=True)]
        state=item.child(state,v)
    last=steps[-1]
    d=last.den
    g=gcd(state[0],d)
    a,b=state[0]//g,d//g
    jump=nearest(a,b)*b-a
    col=spec.columns[last.label]
    x=tuple(v*b+a*y for v,y in zip(z,col,strict=True))
    e=tuple(jump*y for y in col)
    result=readings(x,e,spec.weights)
    price=task.opt.limit*task.gain
    return Input(result,100*b,price.numerator//price.denominator)


def canonical():
    return compile_bounds(SENSORS,100).bounds()


def secants():
    program=compile_bounds([SENSORS[i] for i in SMALL],100)
    return tuple(tuple(v[SMALL.index(i)] if i in SMALL else 0 for i in range(len(SENSORS)))+
                 (v[-1],) for v in program.bounds())


def evidence(row,record):
    a=row[-1]
    z=sum(x*y for x,y in zip(row[:-1],record.values,strict=True))
    if a>0:
        # z + a * unit * integral_price >= 0
        return -z>a*record.unit*record.limit
    return z<(-a)*record.unit*(record.limit+1)


@dataclass(frozen=True)
class Gate:
    rows: tuple[tuple[int,...],...]

    def __post_init__(self):
        menu=canonical()
        require(all(r in menu and all(type(v) is int for v in r) for r in self.rows),
                "not an independently valid readout")
        require(len(set(self.rows))==len(self.rows),"duplicate gate")

    def evaluate(self,record):
        for i,row in enumerate(self.rows,1):
            if evidence(row,record):
                return row[-1]<0,i
        return None,len(self.rows)

    def export(self):
        return dict(target=100,probes=SENSORS,coefficients=self.rows)

    @classmethod
    def load(cls,doc):
        require(set(doc)=={"target","probes","coefficients"} and doc["target"]==100 and
                tuple(map(tuple,doc["probes"]))==SENSORS,"invalid probe menu")
        return cls(tuple(map(tuple,doc["coefficients"])))


def train(experience,width):
    """Solve a finite, constrained weight update on already observed outcomes.

    Minimize unresolved examples per side, then normalized one-sided
    slack, then the number of nonzero entries and the coefficient tuples.
    Slacks are rounded to millionths before summation. Sorting the chosen
    rows by additional coverage reduces expected exit cost without altering
    outputs. The standard width is per direction.
    """
    require(experience and type(width) is int and 1<=width<=6,"fit size")
    pool=canonical()
    coverage={}
    error={}
    for row in pool:
        hits=0
        slack=[]
        for j,(rec,cost) in enumerate(experience):
            if evidence(row,rec):
                hits|=1<<j
                require((cost<=rec.limit)==(row[-1]<0),"inconsistent predicted outcome")
            gap=sum(x*y for x,y in zip(row[:-1],rec.values,strict=True))+row[-1]*cost*rec.unit
            require(gap>=0,"cost violates a certified bound")
            slack.append(round(Fraction(10**6*gap,abs(row[-1])*rec.unit*max(1,cost))))
        coverage[row]=hits
        error[row]=slack
    def loss(rows):
        covered=0
        for row in rows:
            covered|=coverage[row]
        residual=sum(map(min,zip(*(error[row] for row in rows),strict=True)))
        return (-covered.bit_count(),residual,sum(x!=0 for row in rows for x in row),rows)
    choices=[]
    reports=[]
    for s in (1,-1):
        options=[r for r in pool if s*r[-1]>0]
        candidates=sorted(loss(rows) for rows in combinations(options,width))
        best=candidates[0]
        reports.append(dict(side=s,options=len(candidates),hits=-best[0],slack=best[1],
                     tied=sum(r[0]==best[0] for r in candidates)))
        choices.extend(best[3])
    done=0
    ordered=[]
    activity=[]
    while choices:
        row=min(choices,key=lambda r:(-(coverage[r]&~done).bit_count(),r))
        choices.remove(row)
        ordered.append(row)
        done|=coverage[row]
        activity.append(done.bit_count())
    result=Gate(tuple(ordered))
    return result,dict(samples=len(experience),width=width,fit=reports,
                      unresolved=len(experience)-done.bit_count(),covered=activity)
