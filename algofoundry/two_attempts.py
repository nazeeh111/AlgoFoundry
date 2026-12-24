"""A two-attempt policy for exact integer filters.

All observations before a trial use partial real-valued responses. Only
the submitted path is completed and priced. The failed terminal response
is available to a learned selector that reverses one earlier decision.
"""
from dataclasses import asdict, dataclass
from fractions import Fraction
from math import gcd

import numpy as np

from .adjacent import chain
from .adjacent_signals import FEATURES, Sensors
from .rounding import frame, nearest
from .trace_fit import LIMIT, Trial, value

UNITS = 1_000_000
TOTAL = 100_000
BASIC = ("residual", "floor", "phase-1", "uniform-1", "first-1", "distance",
         "quadratic", "inverse", "absolute")
FORECAST = ("next", "half", "next_phase", "next_floor", "sum_floor",
            "damped", "damped_floor", "damped_phase", "opposite")
BRANCH = BASIC+FORECAST+("intercept",)
FAILURE = ("position", "remaining", "reciprocal", "previous_action", "midpoint",
           "sensitivity", "gradient", "relative_midpoint")
PRIORITY = BRANCH+FAILURE
BASIC_IDS = tuple(FEATURES.index(k) for k in BASIC)


def require(test, why):
    if not test:
        raise ValueError(why)


def dot(row, weights):
    return sum(a*b for a,b in zip(row,weights,strict=True))


@dataclass(frozen=True, slots=True)
class Policy:
    branch: tuple[int,...]
    priority: tuple[int,...]
    scale: int = TOTAL

    def __post_init__(self):
        require(len(self.branch)==len(BRANCH) and len(self.priority)==len(PRIORITY),
                "invalid dimensions")
        require(all(type(x) is int for x in (*self.branch,*self.priority,self.scale))
                and self.scale>0, "weights must be rational with positive denominator")

    @classmethod
    def axis(cls, branch, rank):
        require(branch in BRANCH and rank in PRIORITY, "unknown axis")
        return cls(tuple(int(k==branch) for k in BRANCH),
                   tuple(int(k==rank) for k in PRIORITY),1)

    @classmethod
    def load(cls, row):
        require(set(row)=={"branch","priority","scale"},"unknown model fields")
        return cls(tuple(row["branch"]),tuple(row["priority"]),row["scale"])

    def export(self):
        return asdict(self)

    def reduce(self):
        g = gcd(self.scale,*self.branch,*self.priority)
        return Policy(tuple(t//g for t in self.branch),tuple(t//g for t in self.priority),
                      self.scale//g)


def interpolate(a,b,x,y,top=LIMIT):
    """An exact weight update along independently chosen directions."""
    require(all(type(z) is int for z in (x,y,top)) and top>=1 and
            0<=x<=top and 0<=y<=top,"invalid blend")
    def combine(left,right,t):
        return tuple((top-t)*u*b.scale+t*v*a.scale for u,v in zip(left,right,strict=True))
    return Policy(combine(a.branch,b.branch,x),combine(a.priority,b.priority,y),
                  top*a.scale*b.scale).reduce()


START = Policy.axis("next","next")
EXPLORE = Policy.axis("intercept","distance")


def project(sensors, k, step, means, signal):
    """Estimate future errors using fractional displacements, without rounding a suffix."""
    raw, states, choices, children = sensors.options(k,step,means,signal)
    order = sensors.order[k+1:]
    idx = [sorted(order).index(i) for i in order]
    d = step.next_den
    e = np.asarray([[(nearest(v[j],d)*d-v[j])/d for j in idx] for v in children])
    b = sensors.columns[k+1:]
    front = e[:,:1]*b[0]
    total = e@b
    damped = (e/np.arange(1,len(order)+1))@b
    rms = np.sqrt(e**2@(b*b))
    r = abs(front)
    forecasts = np.stack([front,front,front,front,total,damped,damped,damped,total])
    scales = np.array([.75,.5,.75,.75,.25,.75,.75,.75,-.5])
    proposed = states+forecasts*scales[:,None,None]
    zero = np.zeros_like(front)
    floor = .66*np.stack([zero,zero,rms,r,r,zero,r,rms,zero])
    estimated = np.sum(np.maximum(abs(proposed),floor)-proposed*sensors.delta,axis=-1)
    base = raw[:,BASIC_IDS].copy()
    base[:,2:5] += raw[:,0:1]
    costs = np.column_stack([base,np.round(estimated.T,7)])
    require(np.isfinite(costs).all() and np.min(costs)>=-1e-5, "unstable forecast")
    a,b = costs
    scores = np.rint(UNITS*(a-b)/(.05+a+b)).astype(np.int64).tolist()
    return tuple(scores)+(UNITS,), raw, costs, choices, children, states


@dataclass(slots=True)
class Split:
    features: tuple
    raw: object
    costs: object
    options: tuple
    children: tuple
    signals: object


@dataclass(frozen=True, slots=True)
class Attempt:
    path: tuple
    coords: tuple
    row: tuple
    cost: int
    success: bool
    loss: Fraction


class Task:
    """One case at one gain. Separate instances have disjoint private logs."""
    def __init__(self,opt,bits):
        require(type(bits) is int and bits>=0,"bit count")
        self.opt = opt
        self.gain = 1<<bits
        self.schedule = chain(frame(opt),self.gain)
        self.sensors = Sensors.make(opt,self.gain,self.schedule)
        self.h = opt.spec.size-1
        require(self.h>0,"a trial must have at least one free decision")
        self.nodes = {}
        self.log = {}
        self.feedback = {}
        self.lookups = 0
        self.submissions = 0

    def at(self,prefix):
        if not prefix:
            return self.schedule[0],self.sensors.root
        step = self.split(prefix[:-1])
        c = prefix[-1]
        return step.children[c],step.signals[c]

    def split(self,prefix):
        self.lookups += 1
        if prefix not in self.nodes:
            k = len(prefix)
            require(k<self.h and all(type(t) is int and t in (0,1) for t in prefix),
                    "invalid prefix")
            item = self.schedule[1][k]
            self.nodes[prefix] = Split(*project(self.sensors,k,item,*self.at(prefix)))
        return self.nodes[prefix]

    def submit(self,path):
        self.submissions += 1
        if path not in self.log:
            require(len(path)==self.h and all(type(t) is int and t in (0,1) for t in path),
                    "invalid trial")
            p = [None]*(self.h+1)
            steps = self.schedule[1]
            for j,c in enumerate(path):
                p[steps[j].label] = self.split(path[:j]).options[c]
            v,_ = self.at(path)
            p[steps[-1].label] = nearest(v[0],steps[-1].den)
            opt,gain = self.opt,self.gain
            x = opt.spec.construct(p,gain)
            cost = opt.spec.test(x,gain)
            loss = (Fraction(cost,gain)-opt.real)/(opt.limit-opt.real)
            require(loss>=0,"contradictory dual")
            self.log[path] = Attempt(path,tuple(p),tuple(x),cost,loss<=1,loss)
        return self.log[path]

    def rank_rows(self,path):
        """Priorities use only one already observed failure and its visited decisions."""
        if path not in self.feedback:
            trial = self.log[path]
            require(not trial.success,"feedback requested after success")
            rows = [self.split(path[:k]) for k in range(self.h)]
            score = np.array([r.features for r in rows],dtype=np.int64)
            sign = 1-2*np.asarray(path)
            jump = sign*np.array([r.options[1]-r.options[0] for r in rows])
            delta = self.sensors.columns[:-1]*jump[:,None]
            budget = self.gain*(self.opt.limit-self.opt.real)
            # Lift the exact tested response afresh. Structural zero readings
            # must have zero sign even after many floating-point additions.
            y = np.array([float(Fraction(a*b)/budget) for a,b in
                          zip(trial.row,self.opt.spec.weights,strict=True)])
            tilt = self.sensors.delta
            slope = np.sum((np.sign(y)-tilt)*delta,axis=1)
            length = np.sum(abs(delta),axis=1)
            require(np.all(length>0), "zero innovation")
            half = y+.5*delta
            gap = float(trial.loss)-np.sum(abs(half)-tilt*half,axis=1)
            j = np.arange(self.h)
            aux = np.column_stack([j/7.,(self.h-j)/7.,1./(self.h-j),path,
                    gap/(.1+abs(gap)),slope*(-1)/length,-slope/(1+abs(slope)),gap/length])
            require(np.isfinite(aux).all(),"unstable feedback")
            weights = np.column_stack([score*sign[:,None],np.rint(aux*UNITS)]).astype(np.int64)
            self.feedback[path] = tuple(map(tuple,weights.tolist()))
        return self.feedback[path]

    def walk(self,select,flip=None):
        path = ()
        for j in range(self.h):
            c = select(self.split(path))
            require(type(c) is int and c in (0,1),"invalid decision")
            path += (c^int(j==flip),)
        return self.submit(path)

    def propose(self,policy,limit=2):
        require(limit in (1,2),"one or two attempts")
        def decide(v):
            return int(dot(v.features,policy.branch)>0)
        first = self.walk(decide)
        yield first
        if limit==2 and not first.success:
            features = self.rank_rows(first.path)
            j = max(range(self.h),key=lambda k:dot(features[k],policy.priority))
            yield self.walk(decide,j)


class Segment:
    """Evaluate two-dimensional sections through an integer policy."""
    def __init__(self,a,b,top=LIMIT):
        self.a,self.b,self.top = a,b,top

    def branch(self,split):
        return (dot(split.features,self.a.branch)*self.b.scale,
                dot(split.features,self.b.branch)*self.a.scale)

    def priority(self,row):
        return (dot(row,self.a.priority)*self.b.scale, dot(row,self.b.priority)*self.a.scale)

    def record(self,task,path):
        proposal = task.log[path]
        scores = tuple(self.branch(task.split(path[:j])) for j in range(task.h))
        ranks = (() if proposal.success else
                 tuple(self.priority(row) for row in task.rank_rows(path)))
        return Trial(path,scores,proposal.success,ranks)

    def play(self,task,x,y):
        def decide(split):
            return int(value(self.branch(split),x,self.top)>0)
        first = self.record(task,task.walk(decide).path)
        yield first
        if not first.success:
            j = max(range(task.h),key=lambda k:value(first.repair[k],y,self.top))
            yield self.record(task,task.walk(decide,j).path)
