"""A finite verifier for all greedy histories on subquartic forests.

The 32 states are (degree of parent, degree of node, positive message).
Scores are integers from a verified AF3 table. The decision is exact.
"""
from __future__ import annotations

from itertools import combinations_with_replacement, product
from functools import lru_cache
from .matrix import Matrix,validate
from .bridge import code,encode
from .specialize import signatures

DEG = (1,2,3,4)
TYPES = tuple(product(DEG,(0,1)))
STATES = tuple(product(DEG,DEG,(0,1)))


def productions():
    for parent in DEG:
        for d in DEG:
            for children in combinations_with_replacement(TYPES,d-1):
                msg=int(not any(bit for _,bit in children))
                sig=tuple(sorted([parent]+[c for c,_ in children]))
                yield (parent,d,msg),sig,tuple((d,c,b) for c,b in children)


def unsafe_roots():
    for d in (2,3,4):
        for choices in combinations_with_replacement(TYPES,d):
            if sum(bit for _,bit in choices)>=2:
                yield tuple(c for c,_ in choices),tuple((d,c,b) for c,b in choices)


RULES=tuple(productions())
BAD=tuple(unsafe_roots())


def bottlenecks(score):
    """Least attainable subtree peak by unrestricted height, with ties allowed."""
    infinity=max(score.values())+1
    values={q:infinity for q in STATES}
    for depth in range(1,1+len(STATES)+1):
        last=values
        values=last.copy()
        for state,sig,sub in RULES:
            offer=max([score[sig]]+[last[k] for k in sub])
            if offer<values[state]:
                values[state]=offer
        if values==last:
            return values,depth
    raise ArithmeticError("a minimum-size realization cannot repeat a state on a branch")


def smallest(score, threshold):
    """Minimize order among subtrees admitted under a fixed peak limit."""
    values={}
    eligible=[(s,t) for s,k,t in RULES if score[k]<=threshold]
    for _ in range(len(STATES)+1):
        last=values
        values=last.copy()
        for state,sub in eligible:
            if all(q in last for q in sub):
                size=1+sum(last[q][0] for q in sub)
                if state not in values or size<values[state][0]:
                    values[state]=(size,sub)
        if values==last:
            return values
    raise ArithmeticError("minimum-size fixed point failed")


def counterexample(score,values):
    thresholds={}
    for sig,children in BAD:
        if max(values[c] for c in children)<=score[sig]:
            thresholds.setdefault(score[sig],[]).append(children)
    best=None
    for bound,bad in sorted(thresholds.items(),reverse=True):
        costs=smallest(score,bound)
        for roots in bad:
            n=1+sum(costs[q][0] for q in roots)
            if best is not None and n>=len(best):
                continue
            parents=[-1]
            todo=[(0,q) for q in reversed(roots)]
            while todo:
                i,q=todo.pop()
                j=len(parents)
                parents.append(i)
                todo.extend((j,s) for s in reversed(costs[q][1]))
            if len(parents)!=n:
                raise ArithmeticError("incorrect witness length")
            best=parents
        if best is not None and len(best)==3:
            break
    return best


def certify(score):
    if set(score)!=set(signatures()) or any(type(x) is not int for x in score.values()):
        raise ValueError("need 70 integer scores")
    v,rounds=bottlenecks(score)
    # Infeasible child states have value max(score)+1. A positive margin
    # is a proof, but its magnitude is clipped by that sentinel.
    gap=min(max(v[q] for q in sub)-score[s] for s,sub in BAD)
    parents=None if gap>0 else counterexample(score,v)
    if (parents is None)!=(gap>0):
        raise ValueError("inconsistent certificate")
    return {"safe":gap>0,"values":[[p,d,b,v[p,d,b]] for p,d,b in STATES],
            "rounds":rounds,"clipped_margin":gap,"parents":parents}


def layout(parents):
    """Glue a fresh square along a free side of its parent.

    Entries are row/column pairs. The root has input pair (0,1) so it wins
    any tie under canonical forward-pair enumeration.
    """
    if not parents or parents[0]!=-1:
        raise ValueError("missing root")
    faces=[[(0,0),(0,1),(1,1),(1,0)]]
    free=[faces[0].copy()]
    for v,p in enumerate(parents[1:],1):
        if not 0<=p<v or not free[p]:
            raise ValueError("invalid subquartic tree")
        r,c=free[p].pop(0)
        z=v+1
        introduced=[(r,z),(z,z),(z,c)]
        faces.append([(r,c)]+introduced)
        free.append(introduced)
    edges=sorted({pair for face in faces for pair in face})
    ids={e:i for i,e in enumerate(edges)}
    incidence=[sorted(ids[e] for e in face) for face in faces]
    t=Matrix("square-tree",len(parents)+1,len(parents)+1,
             tuple((r,c,0,0,0) for r,c in edges))
    return t,incidence


def adjacency(parents):
    adj=[set() for _ in parents]
    for v,u in enumerate(parents[1:],1):
        if not 0<=u<v:
            raise ValueError("not a tree")
        adj[u].add(v)
        adj[v].add(u)
    return adj


def forced_values(parents):
    """Optimal cardinality if each possible first face were forced."""
    adj=adjacency(parents)
    @lru_cache(None)
    def states(i,previous):
        pairs=[states(j,i) for j in adj[i] if j!=previous]
        return 1+sum(out for _,out in pairs),sum(max(u,v) for u,v in pairs)
    return [states(i,-1)[0] for i in range(len(adj))]


def pushforward(t,p):
    """Construct a scalar circuit of cost C(p) + m - 1 for a zero-shift matrix."""
    validate(t,p)
    stride=2*code(t.n,t.n-1)+1
    refs=[(0,code(t.n,j)) for j in range(t.n)]
    ops=[]
    def add(left,right):
        a,x=left
        b,y=right
        ops.append([a,b,y-x,0,0])
        return len(ops),x
    for a,b,x,y,z in p["ops"]:
        if (x,y,z)!=(0,0,0):
            raise ValueError("nonconstant input shift")
        refs.append(add(refs[a],refs[b]))
    outputs=[(refs[j][0],refs[j][1]+stride*code(t.m,i))
             for i,(j,*_) in enumerate(p["out"])]
    q=outputs[0]
    for item in outputs[1:]:
        q=add(q,item)
    target=encode(t)
    program={"task":target.name,"inputs":1,"ops":ops,"out":[[q[0],q[1],0,0]]}
    validate(target,program)
    return target,program
