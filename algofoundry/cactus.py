"""Decide whether degree-signature greedy is exact on every subquartic cactus.

A decoration is a tuple of child blocks. A length-one block is a single
bridge. A longer block is a path whose ends attach to the same parent.
"""
from heapq import heappop,heappush
from itertools import combinations_with_replacement, product
from functools import lru_cache
from .specialize import signatures
from .matrix import Matrix

D=(1,2,3,4)
CY=(2,3,4)
ATOMS=tuple([((d,),b) for d in D for b in (0,1)]+
            [(s,b) for s in combinations_with_replacement(CY,2) for b in (0,1,2)])


@lru_cache(None)
def options(slots):
    result=[]
    for n in range((slots+1)//2,slots+1):
        for blocks in combinations_with_replacement(ATOMS,n):
            ends=tuple(sorted(d for e,_ in blocks for d in e))
            if len(ends)==slots:
                result.append((ends,sum(x[1] for x in blocks),blocks))
    return tuple(result)


def append(path,w):
    """Optimum with endpoints free/forbidden, normalized by the free optimum."""
    if not path:
        z=-max(0,w)
        return 0,z,z,z
    _,x,y,z=path
    a=max(0,w+x)
    return 0,-a,max(y,w+z)-a,y-a


def relax(dest,key,cost,tree):
    old=dest.get(key)
    if old is None or cost<old[0]:
        dest[key]=(cost,tree)
        return True
    return False


def attainable(d,slots,values):
    for ends,penalty,blocks in options(slots):
        if not all((d,b) in values for b in blocks):
            continue
        terms=[values[d,b] for b in blocks]
        yield (ends,penalty,max((c[0] for c,t in terms),default=-10**18),
               1+sum(c[1] for c,t in terms),tuple(t for c,t in terms))


def transitions(scores,values):
    # Each path vertex reserves two slots for cycle neighbors.
    edges={}
    for d in CY:
        for ends,k,peak,n,branch in attainable(d,d-2,values):
            for prev,nxt in product(CY,repeat=2):
                sig=tuple(sorted(ends+(prev,nxt)))
                if sig in scores:
                    relax(edges,(prev,d,nxt,1-k),(max(scores[sig],peak),n),branch)
    out={}
    for (a,b,nxt,w),(cost,branch) in edges.items():
        out.setdefault((a,b),[]).append((nxt,w,cost,branch))
    return out


def cycles(values,scores):
    edges=transitions(scores,values)
    result={}
    for p,first in product(CY,repeat=2):
        start=(p,first,())
        zero=(-10**18,0)
        seen={start:(zero,())}
        queue=[(zero,start)]
        while queue:
            cost,state=heappop(queue)
            if seen[state][0]!=cost:
                continue
            path=seen[state][1]
            prev,d,dp=state
            for nxt,w,c,vertex in edges.get((prev,d),()):
                matrix=append(dp,w)
                total=(max(cost[0],c[0]),cost[1]+c[1])
                extended=path+(vertex,)
                if nxt==p and dp:
                    atom=(tuple(sorted((first,d))),-matrix[3])
                    relax(result,(p,atom),total,extended)
                key=(d,nxt,matrix)
                if relax(seen,key,total,extended):
                    heappush(queue,(total,key))
    return result


def closure(scores):
    values={}
    changes=0
    while True:
        new=values.copy()
        for d in D:
            for ends,k,peak,n,branch in attainable(d,d-1,values):
                for p in D:
                    sig=tuple(sorted(ends+(p,)))
                    if sig in scores:
                        relax(new,(p,((d,),int(k==0))),(max(scores[sig],peak),n),(branch,))
        for key,(cost,block) in cycles(values,scores).items():
            relax(new,key,cost,block)
        if all(key in values and values[key][0]==cost for key,(cost,_) in new.items()):
            return new,changes
        changes+=1
        if changes>1000:
            raise ArithmeticError("non-convergent grammar")
        values=new


def unsafe(scores):
    """Return one unsafe root per possible signature, plus branch peak bounds."""
    values,rounds=closure(scores)
    failures={}
    for d in (2,3,4):
        for sig,k,peak,n,tree in attainable(d,d,values):
            if k>=2 and sig in scores and peak<=scores[sig]:
                relax(failures,sig,(peak,n),tree)
    return failures,values,rounds


def compact_witness(scores,sig):
    limited={s:0 for s,x in scores.items() if x<=scores[sig]}
    return unsafe(limited)[0][sig][1]


def synthesize_order():
    """Peel signatures that cannot be the root of an unsafe example."""
    remaining=set(signatures())
    strata=[]
    while remaining:
        bad,_,_=unsafe({s:0 for s in sorted(remaining)})
        free=remaining-set(bad)
        if not free:
            return {"layers":strata,"core":[[list(s),bad[s][1]] for s in sorted(bad)]}
        strata.append(sorted(free))
        remaining-=free
    return {"layers":strata,"core":[]}


def as_matrix(tree):
    """Realize a cactus as four-cycle intersections in a bipartite graph."""
    squares=[]
    vertices={0:0,1:1,2:0,3:1}
    def fresh(parity):
        v=len(vertices)
        vertices[v]=parity
        return v
    def attach(square,children,start):
        squares.append(square)
        current=start
        for block in sorted(children,key=len,reverse=True):
            if len(block)==1:
                if current>3:
                    raise ValueError("degree overflow")
                a,b=square[current],square[(current+1)%4]
                attach((a,b,fresh(vertices[a]),fresh(vertices[b])),block[0],1)
                current+=1
            elif len(block)>=2:
                if current>2:
                    raise ValueError("cycle needs adjacent free sides")
                a,z,b=[square[(current+j)%4] for j in range(3)]
                around=[a]+[fresh(1-vertices[z]) for _ in block[1:]]+[b]
                for j,node in enumerate(block):
                    attach((z,around[j],fresh(vertices[z]),around[j+1]),node,1)
                current+=2
            else:
                raise ValueError("empty block")
    attach((0,1,2,3),tree,0)
    inputs={v:i for i,v in enumerate(v for v in vertices if vertices[v]==0)}
    outputs={v:i for i,v in enumerate(v for v in vertices if vertices[v]==1)}
    def entry(x,y):
        if x in inputs:
            x,y=y,x
        return outputs[x],inputs[y]
    faces=[{entry(q[i-1],q[i]) for i in range(4)} for q in squares]
    bonds=set().union(*faces)
    return Matrix("cycle-blocks",len(inputs),len(outputs),
                  tuple((r,c,0,0,0) for r,c in sorted(bonds))),faces
