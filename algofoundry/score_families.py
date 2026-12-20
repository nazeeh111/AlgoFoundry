"""Synthetic scalar teachers and their independent finite presentations.

For a two-dimensional coefficient ring, powers and products have distinct
meanings on three panels. The learner sees only an unrooted scalar oracle.
"""
from functools import lru_cache
from .interaction import Algebra,require
from .realize import unit
from .train_laws import source_record

FAMILIES=("split","tangent","rotation","star-only","path-only","reversal","outside","hardest")
PROBE_FAMILIES=("regular","scaled","signed","tangent","rotation","reversal")


def structure(spec):
    a,b=spec["offsets"]
    h=(1,0)
    if spec["kind"]=="outside":
        # A self-adjoint but generally nonmultiplicative lift, including
        # the seven-site obstruction from the dimension proof.
        m,n=spec["products"]
        t,u,v=spec["operator"]
        def cross(x,y):
            return x[0]*y[0]+x[1]*y[1]
        def lift(x):
            return (t*x[0]+u*x[1],u*x[0]+v*x[1])
        def merge(x,y):
            return (m*x[0]*y[0],n*x[1]*y[1])
    else:
        k=spec["square"]
        r,s=spec["path"],spec["branch"]
        q,f=spec["weights"]
        require(k*q*q!=f*f and (r[1] or s[1]),"degenerate source")
        def mul(x,y):
            return (x[0]*y[0]+k*x[1]*y[1],x[0]*y[1]+x[1]*y[0])
        def cross(x,y):
            i,j=mul(x,y)
            return q*i+f*j
        def lift(x):
            return mul(x,r)
        def merge(x,y):
            return mul(s,mul(x,y))
    return a,b,h,cross,lift,merge


def reference(spec):
    a,b,h,cross,lift,merge=structure(spec)
    basis=[unit(i,4) for i in range(4)]
    def extend(z,mark):
        p,c,*x=z
        i,j=lift(x)
        return (0 if mark else p,(0 if mark else a*p+c)+b*p+cross(h,x),p+i,j)
    def glue(v,w):
        p,c,*x=v
        q,t,*y=w
        i,j=merge(x,y)
        return (p*q,p*t+q*c+cross(x,y),p*y[0]+q*x[0]+i,p*y[1]+q*x[1]+j)
    def gram(v,w):
        p,c,*x=glue(v,w)
        return a*p+c
    def table(flag):
        return tuple(zip(*(extend(z,flag) for z in basis),strict=True))
    g=tuple(tuple(gram(v,w) for w in basis) for v in basis)
    m=tuple(tuple(tuple(glue(v,w)[j] for w in basis) for v in basis) for j in range(4))
    return Algebra(basis[0],(a,1,0,0),g,m,table(False),table(True))


def tensor_value(spec,i,j):
    """Direct evaluation without matrix reconstruction or the learned maps."""
    q,f=spec["weights"]
    k=spec["square"]
    a,b=1,0
    for t,(x,y) in zip((i,j),(spec["path"],spec["branch"])):
        for _ in range(t):
            a,b=a*x+k*b*y,b*x+a*y
    return a*q+b*f


@lru_cache(None)
def edge_supports(p):
    supports=[]
    for mask in range(1,1<<(len(p)-1)):
        if mask.bit_count()<2:
            continue
        adj=[[] for _ in p]
        for v,u in enumerate(p[1:],1):
            if mask>>(v-1)&1:
                adj[v].append(u)
                adj[u].append(v)
        if sum(bool(row) for row in adj)==mask.bit_count()+1:
            supports.append((mask,adj))
    return supports


def scalar(spec,p,marks=()):
    """Enumerate connected edge subsets. Exact on small trees of any rooting."""
    require(len(p)<=12 and p[0]==-1 and all(0<=u<i for i,u in enumerate(p) if i),
            "scalar teacher domain")
    a,b,h,cross,lift,merge=structure(spec)
    needed=sum(1<<(i-1) for i in set(marks))
    total=a*len(p)+b*(len(p)-1) if not needed else b if needed.bit_count()==1 else 0
    for mask,rows in edge_supports(tuple(p)):
        if (mask&needed)!=needed:
            continue
        if spec["kind"]!="outside":
            leaves=sum(len(z)==1 for z in rows)
            total+=tensor_value(spec,mask.bit_count()-leaves,leaves-2)
        else:
            root=next(i for i,r in enumerate(rows) if len(r)>1)
            def group(nodes,parent):
                values=[branch(i,parent) for i in nodes]
                result=values[0]
                for z in values[1:]:
                    result=merge(result,z)
                return result
            def branch(i,parent):
                rest=[j for j in rows[i] if j!=parent]
                return lift(group(rest,i)) if rest else h
            total+=cross(branch(rows[root][0],root),group(rows[root][1:],root))
    return total


def choose(rng,kind,j):
    """Unseen teachers. No output depends on the learner or its predictions."""
    a,b=rng.randint(-11,11),rng.randint(-11,11)
    if kind=="hardest":
        return dict(kind="outside",offsets=[0,0],products=[0,j%2],operator=[0,1,0])
    grid=[-9,-7,-4,-2,-1,1,2,4,7,9]
    draw=lambda:rng.choice(grid)
    if kind=="outside":
        return dict(kind=kind,offsets=[a,b],products=[draw(),draw()],operator=[draw(),draw(),draw()])
    square={"split":1,"tangent":0,"rotation":-1,"star-only":0,"path-only":0,"reversal":-1}[kind]
    w,m=draw(),draw()
    while square*w*w==m*m:
        m=draw()
    r,s=[draw(),draw()],[draw(),draw()]
    if kind=="star-only":
        r[1]=0
    elif kind=="path-only":
        s[1]=0
    elif kind=="reversal":
        # Deliberately put the changing coordinate at a large mean.
        w,m=7,1
        r,s=[rng.choice([-9,9]),draw()],[rng.choice([-1,1]),0]
        if j%2:
            r,s=s,r
    return dict(kind=kind,offsets=[a,b],square=square,weights=[w,m],path=r,branch=s)


def probe(rng,kind,j):
    """Create scalars for an independent order-policy evaluation."""
    active="fork" if j%2 else "path"
    if kind in ("regular","scaled","signed"):
        a,b,first,second=source_record(rng,active)
        w,x,y=first
        f,t,z=second
        if kind=="signed":
            f=-f
            if f==-w:
                f=-w-1
        if kind=="scaled":
            x,y,t,z=4*x,4*y,4*t,4*z
        # Double the two rates to stay integral in the split basis.
        spec=dict(kind=kind,offsets=[a,b],square=1,weights=[w+f,w-f],
                  path=[x+t,x-t],branch=[y+z,y-z])
        if kind!="scaled":
            # For the matching distribution use original scales directly.
            return [a,b,w+f,w*x+f*t,w*y+f*z,w*x*x+f*t*t,w*y*y+f*z*z]
    else:
        spec=choose(rng,kind,j)
        if kind!="reversal":
            spec["path" if j%2 else "branch"][1]=0
    return spec["offsets"]+[tensor_value(spec,i,k) for i,k in ((0,0),(1,0),(0,1),(2,0),(0,2))]
