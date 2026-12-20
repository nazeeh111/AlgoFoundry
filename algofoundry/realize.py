"""Recover a rational tree program by exact, incremental moment fitting.

The caller supplies only an unrooted scalar oracle. Its observations are
deduplicated by isomorphism. A basis entry is an ordinary rooted tree or
None for a formal detached unit of score. The deployed program keeps only
numeric arrays.
"""
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from .interaction import Algebra, dot, encode, mv, number, require

LEAF=()
DETACHED=None


def parents(tree):
    out=[]
    def place(t,p):
        v=len(out)
        out.append(p)
        for child in t:
            place(child,v)
    place(tree,-1)
    return out


def shape(t):
    return "+" if t is None else "("+''.join(map(shape,t))+")"


def free(t):
    graph=[[] for _ in parents(t)]
    for i,p in enumerate(parents(t)):
        if p>=0:
            graph[p].append(i)
            graph[i].append(p)
    def at(u,p):
        return tuple(sorted(at(v,u) for v in graph[u] if v!=p))
    return min(at(u,-1) for u in range(len(graph)))


def join(*trees):
    return tuple(sorted(z for t in trees for z in t))


def raise_root(t):
    return None if t is None else (t,)


def transpose(matrix):
    return tuple(zip(*matrix,strict=True))


def inverse(matrix):
    rows=[[Q(x) for x in r]+[Q(int(i==j)) for j in range(len(matrix))]
          for i,r in enumerate(matrix)]
    for col in range(len(rows)):
        pivot=next((i for i in range(col,len(rows)) if rows[i][col]),None)
        require(pivot is not None,"singular gluing matrix")
        rows[col],rows[pivot]=rows[pivot],rows[col]
        a=rows[col][col]
        w=rows[col]=[x/a for x in rows[col]]
        for i,x in enumerate(rows):
            if i!=col and x[col]:
                rows[i]=[u-x[col]*v for u,v in zip(x,w)]
    return tuple(tuple(map(number,r[len(rows):])) for r in rows)


def unit(i,n):
    return tuple(int(j==i) for j in range(n))


class Observations:
    def __init__(self,oracle):
        self.oracle=oracle
        self.history=[]
        self.cache={}

    def __call__(self,*trees):
        # Gluing one detached unit into an otherwise ordinary input adds
        # exactly one. A second such finite difference vanishes.
        count=trees.count(DETACHED)
        if count:
            return int(count==1)
        key=free(join(*trees))
        if key not in self.cache:
            value=number(self.oracle(parents(key)))
            self.cache[key]=value
            self.history.append(dict(tree=shape(key),value=encode(value)))
        return self.cache[key]


def square(f,basis):
    return tuple(tuple(f(a,b) for b in basis) for a in basis)


def solve(obs,basis):
    """Fit products and ordinary extension from a symmetric Gram system."""
    n=len(basis)
    G=square(obs,basis)
    inv=inverse(G)
    unit0=unit(0,n)
    read=G[0]
    columns=tuple(mv(inv,[obs(c,raise_root(b)) for c in basis]) for b in basis)
    up=transpose(columns)
    products={(i,j):mv(inv,[obs(a,basis[i],basis[j]) for a in basis])
              for i,j in combinations_with_replacement(range(n),2)}
    product=tuple(square(lambda i,j: products[min(i,j),max(i,j)][k],range(n))
                  for k in range(n))
    if DETACHED in basis:
        det=unit(basis.index(DETACHED),n)
        present=G[basis.index(DETACHED)]
        mark=tuple(tuple(up[i][j]-unit0[i]*present[j]-det[i]*read[j]
                         for j in range(n)) for i in range(n))
    else:
        # A classical ordinary-only reconstruction makes no extrapolation
        # to marked edges. Using the ordinary map is the frozen control.
        mark=up
    return Algebra(unit0,read,G,product,up,mark)


def residual(obs,basis,x,y):
    gram=square(obs,basis)
    a=[obs(x,u) for u in basis]
    b=[obs(y,u) for u in basis]
    return obs(x,y)-dot(a,mv(inverse(gram),b))


def fit(oracle,*,repair=False,limit=6):
    """Learn the initial program, with optional closure testing.

    The two starting directions are formal identity operations. A nonzero
    Gram residual adds a coordinate. Closure testing is a heuristic for
    choosing further experiments. No all-sizes claim follows from a finite
    run without an independent rank bound.
    """
    obs=Observations(oracle)
    basis=[LEAF,DETACHED]
    updates=[]
    def update(cause):
        model=solve(obs,basis)
        updates.append(dict(basis=list(map(shape,basis)),cause=cause,measurements=len(obs.history),
                            weights=model.payload()))
        return model
    model=update("initial")
    outcome="rank bound supplied"
    while True:
        if not repair and len(basis)>=3:
            break
        ordinary=[t for t in basis if t is not None]
        borders={raise_root(t) for t in ordinary}
        borders.update(join(x,y) for x,y in combinations_with_replacement(ordinary,2))
        borders=sorted(borders-set(ordinary),key=lambda t:(len(shape(t)),shape(t)))
        witness=None
        for x in borders:
            v=residual(obs,basis,x,x)
            if v:
                witness=(v,[x])
                break
        if witness is None and repair:
            for i,x in enumerate(borders):
                for y in borders[:i]:
                    v=residual(obs,basis,x,y)
                    if v:
                        witness=(v,[x,y])
                        break
                if witness:
                    break
        if not witness:
            outcome="tested residuals vanished"
            break
        v,add=witness
        require(len(basis)+len(add)<=limit,"rank budget exhausted")
        basis.extend(add)
        model=update(dict(trees=list(map(shape,add)),residual=encode(v)))
    return model,dict(history=obs.history,updates=updates,stop=outcome)


def path_control(oracle):
    """Symmetric rank-three ordinary reconstruction without a detached unit."""
    obs=Observations(oracle)
    basis=[LEAF,(LEAF,),((LEAF,),)]
    model=solve(obs,basis)
    return model,obs.history


def fit_mark(model,oracle):
    """Fit the new symmetric operator entry by entry with one marked edge.

    Each entry is one marked experiment on two ordinary basis trees. No
    assumption about detached subtrees is used in this control.
    """
    basis=[LEAF,(LEAF,),((LEAF,),)]
    n=len(basis)
    require(model.width==n,"three ordinary probes required")
    matrix=[[0]*n for _ in range(n)]
    history=[]
    for i,j in combinations_with_replacement(range(n),2):
        tree=tuple(list(basis[i])+[basis[j]])
        p=parents(tree)
        edge=1 if not basis[i] else len(parents(basis[i]))
        value=number(oracle(p,edge))
        matrix[i][j]=matrix[j][i]=value
        history.append(dict(parent=p,mark=edge,value=encode(value)))
    inv=inverse(model.gram)
    mark=transpose([mv(inv,row) for row in matrix])
    return Algebra(model.unit,model.read,model.gram,model.product,model.up,mark),history
