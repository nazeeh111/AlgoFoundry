"""Compile binary incidence matrices using the synthesized cycle observer.

This is a specialized branch of the compiler. It refuses unsupported inputs.
A frozen AF3 table may rank within a proved-safe layer. Its numerical values
play no role in proof of optimality.
"""
from __future__ import annotations
from collections import defaultdict
from itertools import combinations
from .matrix import validate


def squares(t):
    """Enumerate all repeated input pairs. Reject nonlinear intersections."""
    by_row=[[] for _ in range(t.m)]
    for r,c,x,y,z in t.edges:
        if (x,y,z)!=(0,0,0):
            raise ValueError("need a zero-shift incidence matrix")
        by_row[r].append(c)
    seen=defaultdict(list)
    for r,cols in enumerate(by_row):
        for pair in combinations(sorted(cols),2):
            seen[pair].append(r)
            if len(seen[pair])>2:
                raise ValueError("pair shared by more than two rows")
    faces=[]
    incidence=defaultdict(list)
    for (a,b),rows in sorted(seen.items()):
        if len(rows)==2:
            i=len(faces)
            faces.append((a,b,*rows))
            for c in (a,b):
                for r in rows:
                    incidence[r,c].append(i)
    adj=[set() for _ in faces]
    for users in incidence.values():
        if len(users)>2:
            raise ValueError("entry in three witnesses")
        if len(users)==2:
            i,j=users
            if j in adj[i]:
                raise ValueError("two witnesses share a pair")
            adj[i].add(j)
            adj[j].add(i)
    return faces,adj


def cycle_blocks(g):
    """Iterative DFS. Fundamental cycles must be pairwise edge disjoint."""
    n=len(g)
    order=[-1]*n
    parent=[-1]*n
    used=set()
    rings=[]
    time=0
    for u,ns in enumerate(g):
        if len(ns)>4 or u in ns or any(v<0 or v>=n or u not in g[v] for v in ns):
            raise ValueError("expected subquartic simple undirected graph")
    for root in range(n):
        if order[root]>=0:
            continue
        order[root]=time
        time+=1
        stack=[(root,iter(sorted(g[root])))]
        while stack:
            u,it=stack[-1]
            v=next(it,None)
            if v is None:
                stack.pop()
            elif order[v]<0:
                order[v]=time
                time+=1
                parent[v]=u
                stack.append((v,iter(sorted(g[v]))))
            elif v!=parent[u] and order[v]<order[u]:
                chain=[v,u]
                a=u
                while a!=v:
                    if a in used or parent[a]<0:
                        raise ValueError("edge in overlapping cycles")
                    used.add(a)
                    a=parent[a]
                    if a!=v:
                        chain.append(a)
                rings.append(chain)
    return rings


def schedule(g,prior=None,*,audit=False,table=None):
    """Linear-time scheduler on a given conflict graph of the accepted class.

    In the primary priority layer are leaves, isolated nodes, and degree-two
    neighbors of the unique junction in a cycle. Other nodes wait. All
    nonempty priorities fit in a constant number of buckets. Invalidation
    is lazy. The clock for a vertex changes only when it needs rescoring.
    """
    adj=[set(v) for v in g]
    n=len(g)
    rings=cycle_blocks(adj)
    member=[[] for _ in g]
    junctions=[]
    intact=[True]*len(rings)
    for j,ring in enumerate(rings):
        junctions.append(sum(len(adj[p])>2 for p in ring))
        for v in ring:
            member[v].append(j)
    if prior and table:
        raise ValueError("choose either the learned table or symbolic tie scores")
    ranks=table or prior
    scores=sorted(set(ranks.values()),reverse=True) if ranks else [0]
    rank={s:k for k,s in enumerate(scores)}
    queues=[[] for _ in range(2*len(scores))]
    stamp=[0]*n
    live=[True]*n

    def priority(u):
        d=len(adj[u])
        on=d==2 and any(intact[i] and junctions[i]==1 for i in member[u])
        sig=tuple(sorted(len(adj[p]) for p in adj[u]))
        if table:
            return rank[table[int(on),sig]]
        top=d<=1 or (on and sig[-1]>=3)
        return (0 if top else len(scores))+rank[prior[sig] if prior else 0]

    def push(u):
        stamp[u]+=1
        queues[priority(u)].append((u,stamp[u]))
    for v in range(n):
        push(v)
    chosen=[]
    remaining=n
    while remaining:
        for bucket in queues:
            while bucket and (not live[bucket[-1][0]] or stamp[bucket[-1][0]]!=bucket[-1][1]):
                bucket.pop()
            if bucket:
                break
        u,_=bucket.pop()
        if audit:
            if priority(u)!=min(priority(v) for v in range(n) if live[v]):
                raise ValueError("stale priority")
            for j,ring in enumerate(rings):
                if intact[j] and junctions[j]!=sum(len(adj[x])>2 for x in ring):
                    raise ValueError("wrong junction count")
        chosen.append(u)
        deleted=[u]+sorted(adj[u])
        remaining-=len(deleted)
        touched={}
        affected={}
        for v in deleted:
            live[v]=False
            for j in member[v]:
                if intact[j]:
                    intact[j]=False
                    affected.update(dict.fromkeys(rings[j]))
        for v in deleted:
            for x in sorted(adj[v]):
                if live[x]:
                    touched.setdefault(x,len(adj[x]))
                    adj[x].remove(v)
            adj[v].clear()
        for v,old in touched.items():
            affected[v]=None
            affected.update(dict.fromkeys(sorted(adj[v])))
            if old>2>=len(adj[v]):
                for j in member[v]:
                    if intact[j]:
                        junctions[j]-=1
                        if junctions[j]<=1:
                            affected.update(dict.fromkeys(rings[j]))
        for v in affected:
            if live[v]:
                push(v)
    return chosen


def emit(t,faces,selected):
    """Form one sum per selected square, then reduce each residual row."""
    rows=[set() for _ in range(t.m)]
    for r,c,*_ in t.edges:
        rows[r].add(c)
    ops=[]
    for i in selected:
        a,b,r,s=faces[i]
        for j in (r,s):
            rows[j].remove(a)
            rows[j].remove(b)
            rows[j].add(t.n+len(ops))
        ops.append([a,b,0,0,0])
    outputs=[]
    for terms in rows:
        a,*others=sorted(terms)
        for b in others:
            ops.append([a,b,0,0,0])
            a=t.n+len(ops)-1
        outputs.append([a,0,0,0])
    result={"task":t.name,"inputs":t.n,"ops":ops,"out":outputs}
    validate(t,result)
    if len(ops)!=t.direct-len(selected):
        raise ValueError("incorrect reuse count")
    return result


def compile_exact(t,prior=None):
    faces,g=squares(t)
    return emit(t,faces,schedule(g,prior))
