"""Exact weighted noise minimization on two families of sensor responses.

A vertex stores a set of zero readings and the inverse map from these
readings to the free coordinates. A pivot can replace a reading or fix
one integer coordinate. Both use the same fraction-free elimination.
"""
from dataclasses import asdict,dataclass
from fractions import Fraction as F
from .prediction import dot
from .round_space import Optimum
from .scan import check


@dataclass(frozen=True)
class Face:
    inactive:tuple
    free:tuple
    D:int
    matrix:tuple  # response to a unit change at an inactive site, times D
    inverse:tuple

    @classmethod
    def begin(cls,spec):
        T=spec.reverse
        M=tuple(tuple(dot(row,col) for col in zip(*T)) for row in zip(*spec.columns))
        return cls(tuple(range(spec.rank,spec.n+1)),tuple(range(spec.size)),1,M,T)

    def pivot(self,j,row,enter=None,drop=None):
        p=row[j]
        check(p and (enter is None)!=(drop is None),"invalid exchange")
        sign=1 if p>0 else -1
        other=[i for i in range(len(row)) if i!=j]
        def modify(v):
            w=[sign*(p*v[i]-v[j]*row[i])//self.D for i in other]
            if enter is not None:
                w.insert(j,sign*v[j])
            return tuple(w)
        labels=list(self.inactive)
        free=list(self.free)
        if enter is not None:
            labels[j]=enter
        else:
            labels.pop(j)
            free.pop(drop)
        return Face(tuple(labels),tuple(free),abs(p),tuple(map(modify,self.matrix)),
                    tuple(modify(v) for i,v in enumerate(self.inverse) if i!=drop))

    def fix(self,index):
        p=self.free.index(index)
        row=self.inverse[p]
        j=max(range(len(row)),key=lambda j:abs(row[j]))
        return self.pivot(j,row,drop=p)


def perturb(i,row,inactive,D):
    """Numerator coefficients of the infinitesimal terms for site i."""
    return {i:D,**{j:-v for j,v in zip(inactive,row) if v}}


def choose_leave(values,face,signs,j,direction):
    best=None
    for i,(v,row,sgn) in enumerate(zip(values,face.matrix,signs)):
        slope=direction*row[j]
        if sgn*slope>=0:
            continue
        if best is None:
            best=i
            continue
        b=face.matrix[best]
        rate=direction*b[j]
        diff=v*abs(rate)*sgn-values[best]*abs(slope)*signs[best]
        if not diff:
            # Treat the unit response at reading i as perturbed by
            # epsilon**(i+1). Only tied ratios require formal terms.
            a1=perturb(i,row,face.inactive,face.D)
            a2=perturb(best,b,face.inactive,face.D)
            for k in sorted(a1.keys()|a2.keys()):
                diff=a1.get(k,0)*abs(rate)*sgn-a2.get(k,0)*abs(slope)*signs[best]
                if diff:
                    break
            check(diff!=0,"identical formal ratios")
        if diff<0:
            best=i
    check(best is not None,"unbounded response")
    return best


@dataclass(frozen=True)
class Minimum:
    face:Face
    coords:tuple
    row:tuple
    dual:tuple
    norm:int
    pivots:int


def minimize(base,weights,face):
    seen=set()
    while True:
        key=tuple(sorted(face.inactive))
        check(key not in seen,"basis cycle")
        seen.add(key)
        M,D,J=face.matrix,face.D,face.inactive
        shift=tuple(-base[i] for i in J)
        values=tuple(x*D+dot(row,shift) for x,row in zip(base,M))
        signs=[]
        for i,v in enumerate(values):
            if i in J:
                check(not v,"inactive reading")
                signs.append(0)
            else:
                if v==0:
                    aux=perturb(i,M[i],J,D)
                    v=aux[min(aux)]
                signs.append(1 if v>0 else -1)
        gradient=[w*s for w,s in zip(weights,signs)]
        dual=[u*D for u in gradient]
        offset=[]
        for j,i in enumerate(J):
            d=-sum(g*r[j] for g,r in zip(gradient,M))
            dual[i]=d
            if abs(d)>D*weights[i]:
                offset.append((abs(d)-D*weights[i],-j))
        if not offset:
            coords=tuple(dot(row,shift) for row in face.inverse)
            value=dot(map(abs,values),weights)
            check(value==dot(base,dual),"wrong dual value")
            return Minimum(face,coords,values,tuple(dual),value,len(seen)-1)
        j=-max(offset)[1]
        h=choose_leave(values,face,signs,j,1 if dual[J[j]]>0 else -1)
        face=face.pivot(j,M[h],enter=h)


def real(spec):
    result=minimize(spec.base,spec.weights,Face.begin(spec))
    face=result.face
    support=tuple(i for i in range(spec.n+1) if i not in face.inactive)
    directions=tuple(sorted(zip(face.inactive,zip(*face.matrix))))
    opt=Optimum(spec,support,face.D,result.row,result.dual,(),directions)
    check(opt.coords==result.coords and spec.construct(opt.coords,face.D)==opt.row,
          "real coordinates")
    check(spec.test(opt.row,face.D)==result.norm,"real signal")
    check(all(not dot(opt.dual,c) for c in spec.columns),"dual polynomial")
    return opt,result


def axis(face,coords,weights,dual):
    # Prefer a large fractional gap compared with how quickly this
    # coordinate can change on the inactive readings. A priority only.
    best=None
    for i,label in enumerate(face.free):
        frac=coords[i]%face.D
        if not frac:
            continue
        distance=min(frac,face.D-frac)
        rate=0
        for j,u in zip(face.inactive,face.inverse[i]):
            rate=max(rate,abs(u)/max(face.D*weights[j]-abs(dual[j]),face.D/16))
        cost=rate/distance
        if best is None or (cost,label)<best:
            best=cost,label
    return None if best is None else best[1]


class Exhausted(Exception):
    pass


def threshold(opt,root,max_subproblems=4096,max_depth=80):
    spec=opt.spec
    weights=spec.weights
    stats=dict(continuous=0,pivots=0,branches=0,fixed_children=0,integer_witnesses=0)
    path=[]
    answer=None

    def visit(parent,base,assign,C,source=False):
        nonlocal answer
        face=parent.face
        gain=C if source else 1
        u=[x*gain for x in parent.coords]
        j=axis(face,u,weights,parent.dual)
        if j is None:
            y=assign.copy()
            for i,z in zip(face.free,u):
                y[i]=z//face.D
            x=spec.construct(y,C)
            check(spec.test(x,C)<=C*opt.limit,"invalid integer result")
            stats["integer_witnesses"]+=1
            answer=dict(x=x,coords=y)
            return None
        stats["branches"]+=1
        target=u[face.free.index(j)]//face.D
        next_face=face.fix(j)
        children={}
        cuts=[]
        for t,step in ((target,-1),(target+1,1)):
            while True:
                if stats["continuous"]>=max_subproblems:
                    raise Exhausted
                after=[x+t*y for x,y in zip(base,spec.columns[j])]
                trial=minimize(after,weights,next_face)
                stats["continuous"]+=1
                stats["pivots"]+=trial.pivots
                if not trial.face.free:
                    stats["fixed_children"]+=1
                if trial.norm>C*opt.limit*trial.face.D:
                    check(step*dot(spec.columns[j],trial.dual)>0,"cut orientation")
                    cuts.append([trial.face.D,*trial.dual])
                    break
                assign[j]=t
                proof=visit(trial,after,assign,C)
                if answer is not None:
                    return None
                children[t]=proof
                t+=step
        return [j,*cuts,[children[x] for x in sorted(children)]]

    lower=None
    try:
        for a in range(max_depth+1):
            C=1<<a
            evidence=visit(root,[C*v for v in spec.base],[None]*spec.size,C,True)
            path.append(stats.copy())
            if answer is not None:
                proof=dict(spec=asdict(spec),bits=a,x=answer["x"],tree=lower,real=str(opt.real),
                          inactive=[i for i,_ in opt.directions],
                          row=[str(F(v,opt.denominator)) for v in opt.row],
                          dual=[str(F(v,opt.denominator)) for v in opt.dual])
                return dict(status="success",proof=proof,history=path,work=stats)
            lower=evidence
    except Exhausted:
        return dict(status="cap",proof=None,history=path,work=stats)
    return dict(status="precision",proof=None,history=path,work=stats)
