"""Map partial assignments into physical readings and remaining sensitivities.

No integral continuation is constructed when scoring either branch.
Use only the magnitudes of as yet unrealized rounding errors.
"""
from dataclasses import dataclass
from fractions import Fraction as F
import numpy as np
from .scan import check
from .rounding import nearest

KNOTS=(.25,.5,.75,1.,1.25,1.5,2.)
METRICS=("uniform","phase","first")
FEATURES=("residual","floor",*(f"{name}-{k:g}" for name in METRICS for k in KNOTS),
          "distance","quadratic","log_energy","inverse","absolute","peak","peak_square")


@dataclass
class Sensors:
    root:object
    columns:object
    delta:object
    order:list
    largest:object

    @classmethod
    def make(cls,opt,gain,schedule):
        u,path=schedule
        spec=opt.spec
        H=tuple(zip(*spec.columns))
        budget=gain*(opt.limit-opt.real)
        def scale(z,w,d):
            return float(F(w*z,d)/budget)
        root=np.array([scale(b*gain*path[0].den+sum(x*y for x,y in zip(row,u)),w,path[0].den)
              for row,w,b in zip(H,spec.weights,spec.base)])
        axes=[]
        free=list(range(len(path)))
        for step in path:
            ids=[free[i] for i in step.left]
            ray=[scale(row[step.label]*step.scale+sum(row[j]*v for j,v in zip(ids,step.column)),
                 w,step.scale) for row,w in zip(H,spec.weights)]
            axes.append(ray)
            free=ids
        direction=np.asarray(axes,dtype=float)
        dual=np.array([float(F(x,w*opt.denominator)) for x,w in zip(opt.dual,spec.weights)])
        order=[step.label for step in path]
        range_limit=np.abs(direction)
        range_limit[-1]*=.5
        return cls(root,direction,dual,order,np.cumsum(range_limit[::-1],axis=0)[::-1])

    def options(self,k,item,means,y,physical=False):
        """Return a two-by-D matrix of costs and the continuous child states."""
        if physical:
            values=item.options(means)
            children=tuple(item.child(means,v) for v in values)
        else:
            node,values,children=item.alternatives(means)
        z=np.asarray([(t*item.den-means[item.pivot])/item.den for t in values])
        states=y+z[:,None]*self.columns[k]
        a=np.abs(states)
        residual=(a-states*self.delta).sum(axis=1)
        lower=(np.maximum(0,a-self.largest[k+1])*(1.-np.sign(states)*self.delta)).sum(axis=1)
        rem=self.order[k+1:]
        left=sorted(rem)
        idx=[left.index(i) for i in rem]
        d=item.next_den
        phase=np.asarray([[abs(nearest(v[j],d)*d-v[j])/d for j in idx] for v in children])
        future=self.columns[k+1:]
        uniform=np.sqrt((future*future).sum(axis=0)/12.)
        sym=np.sqrt(phase**2@(future*future))
        first=phase[:,0:1]*np.abs(future[0])
        if physical:
            # Absolute continuous reading, scaled signed budget deficit,
            # then three unsigned measures of unresolved sensitivity.
            uniform=np.broadcast_to(uniform,sym.shape)
            signed=a-states*self.delta
            x=np.stack([a,signed,uniform,sym,first],axis=2)
            return np.round(x,7),states,values,children
        extras=[]
        for x in (uniform,sym,first):
            costs=np.maximum(0.,np.asarray(KNOTS)[None,:,None]*x.reshape(-1,1,len(y))-a[:,None,:])
            extras.extend(costs.sum(axis=2).T)
        r=np.array(node)[:,:,4]
        e=(r*r).sum(axis=1)
        sd=item.sd
        # A single set of downstream marginals and the two hypothetical
        # innovations are used for these analytic reference costs.
        inv=r[:,0]**2+np.max(r[:,1:]**2,axis=1)
        observations=np.column_stack([residual,lower,*extras,abs(z),e,np.log1p(e/sd**2),
                                      inv,r.sum(axis=1),r.max(axis=1),(r**2).max(axis=1)])
        check(observations.shape==(2,len(FEATURES)) and np.isfinite(observations).all(),
              "invalid observation")
        return np.round(observations,7),states,values,children


def expand(sensors,schedule,physical=False):
    """All branch observations. Exponential in surplus. For training only."""
    u,path=schedule
    pending=[(u,sensors.root)]
    rows=[]
    for k,step in enumerate(path[:-1]):
        layer=[]
        new=[]
        for means,state in pending:
            features,signals,values,children=sensors.options(k,step,means,state,physical)
            layer.append(features)
            new.extend(zip(children,signals))
        rows.append(np.array(layer))
        pending=new
    return rows


def generate(sensors,schedule,actor,physical=False):
    u,path=schedule
    y=sensors.root
    v=[None]*len(path)
    choices=[]
    for k,step in enumerate(path[:-1]):
        costs,next_y,values,children=sensors.options(k,step,u,y,physical)
        i=actor(costs)
        check(i in (0,1),"bad action")
        choices.append(i)
        u,y=children[i],next_y[i]
        v[step.label]=values[i]
    v[path[-1].label]=nearest(u[0],path[-1].den)
    return tuple(v),tuple(choices)
