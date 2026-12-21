"""One-pass integer filter design by choosing between neighboring values.

The pivot order is fixed by covariance alone. Each decision may use the
fractional displacements induced on remaining coordinates, without asking
for another numerator or consulting a signal cost.
"""
from dataclasses import dataclass
from math import log,sqrt
from .rounding import nearest
from .scan import check

INPUTS=("current","magnitude","log_sd","log_relative_scale","scaled_magnitude",
        "coupling","alignment","current_phase")
RULES=("nearest","linear","quadratic","worst","peak","first-next","soft","phase")


@dataclass(frozen=True)
class Step:
    label:int
    pivot:int
    left:tuple
    scale:int
    den:int
    divided:int
    next_den:int
    column:tuple
    sd:float
    widths:tuple
    correlations:tuple

    def child(self,means,value):
        shift=self.den*value-means[self.pivot]
        return tuple((means[j]*self.scale+m*shift)//self.divided
                     for j,m in zip(self.left,self.column))

    def options(self,means):
        t=nearest(means[self.pivot],self.den)
        return t,t+(1 if self.den*t<=means[self.pivot] else -1)

    def rows(self,means,choice,child):
        """One row for the pivot, one for each as yet uncommitted marginal."""
        def clip(x):
            return round(min(8.,max(-8.,x)),7)
        def err(x,d):
            return (nearest(x,d)*d-x)/d
        u=(choice*self.den-means[self.pivot])/self.den
        own=abs(u)
        result=[(1.,clip(own),clip(log(self.sd)/3),0.,clip(own),0.,0.,
                 clip(abs(err(means[self.pivot],self.den))))]
        for j,z,sd,r in zip(self.left,child,self.widths,self.correlations):
            v=err(z,self.next_den)
            ratio=self.sd/sd
            result.append((0.,clip(abs(v)),clip(log(sd)/3),clip(log(ratio)/3),
                           clip(abs(v)*ratio),clip(abs(r)),clip(4*u*v*r),clip(abs(err(means[j],self.den)))))
        return result

    def alternatives(self,u):
        values=self.options(u)
        children=tuple(self.child(u,v) for v in values)
        rows=tuple(self.rows(u,v,d) for v,d in zip(values,children))
        return rows,values,children


def chain(base,gain):
    state=base.at_gain(gain)
    initial=state.mean
    path=[]
    while state.labels:
        j=min(range(len(state.labels)),key=lambda i:state.cov[i][i])
        left=tuple(i for i in range(len(state.labels)) if i!=j)
        _,after=state.take(j)
        K=state.cov
        d=K[j][j]
        sd=sqrt(d/(state.den*state.scale))
        widths=tuple(sqrt(r[i]/(after.den*after.scale)) for i,r in enumerate(after.cov))
        corr=tuple(correlation(K[i][i],d,K[i][j]) for i in left)
        path.append(Step(state.labels[j],j,left,d,state.den,state.pivot,after.den,
                         tuple(K[i][j] for i in left),sd,widths,corr))
        state=after
    return initial,tuple(path)


def correlation(a,b,c):
    # A conditional covariance can have thousands of bits. Form the
    # squared correlation as a ratio before going to binary64.
    return (-1 if c<0 else 1)*sqrt((c*c)/(a*b))


def scores(rows,name):
    """Analytic competitors. Lower cost is preferred."""
    e=[z[4] for z in rows]
    m=e[0]**2
    f=e[1:]
    if name=="nearest":
        return e[0]
    if name=="linear":
        return sum(e)
    if name=="quadratic":
        return m+sum(v*v for v in f)
    if name=="worst":
        return m+max(f)**2
    if name=="peak":
        return max(e)
    if name=="first-next":
        return m+f[0]**2
    if name=="soft":
        return m+sum(v*v/(1+4*v*v) for v in f)
    if name=="phase":
        return m+sum(v*v/(1+r[5]) for v,r in zip(f,rows[1:]))
    raise ValueError("unknown scoring rule")


def select(rows,rule):
    if callable(rule):
        return int(rule(rows))
    return int(scores(rows[1],rule)<scores(rows[0],rule)-1.e-12)


def generate(schedule,rule):
    u,path=schedule
    coords=[None]*len(path)
    choices=[]
    for step in path[:-1]:
        rows,values,children=step.alternatives(u)
        j=select(rows,rule)
        check(j in (0,1),"invalid decision")
        coords[step.label]=values[j]
        choices.append(j)
        u=children[j]
    coords[path[-1].label]=nearest(u[0],path[-1].den)
    return tuple(coords),tuple(choices)


def submit(opt,gain,schedule,rule):
    coords,choices=generate(schedule,rule)
    x=opt.spec.construct(coords,gain)
    cost=opt.spec.test(x,gain)
    return dict(coords=coords,choices=choices,cost=cost,x=x,success=cost<=opt.limit*gain)


def tree(opt,gain,schedule):
    """All 2**(s-1) latent paths. Training and diagnostic use only."""
    means,path=schedule
    pending=[(means,(None,)*len(path))]
    levels=[]
    for step in path[:-1]:
        layer=[]
        next_layer=[]
        for u,coords in pending:
            rows,values,children=step.alternatives(u)
            layer.append(rows)
            for v,child in zip(values,children):
                j=step.label
                next_layer.append((child,coords[:j]+(v,)+coords[j+1:]))
        levels.append(layer)
        pending=next_layer
    outputs=[]
    costs=[]
    j=path[-1].label
    for u,coords in pending:
        v=nearest(u[0],path[-1].den)
        y=coords[:j]+(v,)+coords[j+1:]
        x=opt.spec.construct(y,gain)
        outputs.append(y)
        costs.append(opt.spec.test(x,gain))
    check(len(set(outputs))==len(outputs)==1<<(len(path)-1),"not a binary tree")
    return levels,costs,outputs
