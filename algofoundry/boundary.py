"""Incrementally execute the synthesized degree-two boundary program.

Scoring needs no cycle oracle. Disjoint sets grow monotonically through
overlapping degree-two lifetimes. See docs/boundary.md for the invariant.
"""
from collections import deque
from pathlib import Path
import json

from .core import ROOT
from .matrix import validate
from .cactus_compiler import squares,emit,cycle_blocks
from .ranker import scalar_groups,scalar_emit

MODEL=ROOT/"model/boundary.json"


def supported(model):
    return (model["program"]==dict(degree=2,left="one",relation="=",right="outside",
                                  rounds="until_stable")
            and model["coefficients"]==[-1,0,0,1])


def naive_priority(graph,live,root):
    """Literal procedure with no labels from the training data."""
    d=len(graph[root])
    if d!=2:
        return -d
    reached={root}
    queue=[root]
    boundary=set()
    while queue:
        i=queue.pop()
        for v in graph[i]:
            if not live[v]:
                raise ValueError("non-residual adjacency")
            if len(graph[v])!=d:
                boundary.add(v)
            elif v not in reached:
                reached.add(v)
                queue.append(v)
    return -d+int(len(boundary)==1)*sum(len(graph[w]) for w in graph[root])


class BoundaryIndex:
    def __init__(self,graph):
        self.adj=list(map(set,graph))
        n=len(graph)
        self.live=[True]*n
        self.left=n
        self.parent=list(range(n))
        self.size=[1]*n
        self.tainted=[False]*n
        self.entered=[False]*n
        self.ports=[None]*n
        self.by_degree=[deque() for _ in range(5)]
        self.by_bonus=[deque() for _ in range(5)]
        self.merges=0
        self.entries=0
        for u,ns in enumerate(self.adj):
            if len(ns)>4 or u in ns or any(not 0<=v<n or u not in self.adj[v] for v in ns):
                raise ValueError("expected a simple subquartic graph")
            self.update(u)

    def find(self,i):
        while self.parent[i]!=i:
            self.parent[i]=self.parent[self.parent[i]]
            i=self.parent[i]
        return i

    def join(self,u,v):
        x,y=self.find(u),self.find(v)
        if self.size[x]<self.size[y]:
            x,y=y,x
            u,v=v,u
        if not self.tainted[x] and not self.tainted[y]:
            self.ports[x].remove((u,v))
            self.ports[y].remove((v,u))
        if x==y:
            return
        self.merges+=1
        self.parent[y]=x
        self.size[x]+=self.size[y]
        self.tainted[x]|=self.tainted[y]
        if not self.tainted[x]:
            self.ports[x].update(self.ports[y])
        else:
            self.ports[x].clear()
        self.ports[y]=None

    def update(self,u):
        d=len(self.adj[u])
        self.by_degree[d].append(u)
        if d!=2:
            return
        if self.entered[u]:
            raise ValueError("second entry into degree two")
        self.entered[u]=True
        self.entries+=1
        self.ports[u]={(u,v) for v in self.adj[u]}
        for v in sorted(self.adj[u]):
            if len(self.adj[v])==2 and self.entered[v]:
                self.join(u,v)
        r=self.find(u)
        if self.tainted[r] or not self.ports[r]:
            return
        (a,x),(b,y)=sorted(self.ports[r])
        if x==y and len(self.adj[x])>=3:
            # Endpoints beat every interior vertex on this component.
            self.by_bonus[len(self.adj[x])].extend(((a,x),(b,x)))

    def take(self):
        for score in (4,3):
            q=self.by_bonus[score]
            while q:
                x,other=q.popleft()
                if not self.live[x] or len(self.adj[x])!=2:
                    continue
                r=self.find(x)
                if self.tainted[r] or (x,other) not in self.ports[r]:
                    continue
                k=len(self.adj[other])
                if k==score:
                    return x
                if k==3 and score==4:
                    self.by_bonus[3].append((x,other))
        for d,q in enumerate(self.by_degree):
            while q:
                x=q.popleft()
                if self.live[x] and len(self.adj[x])==d:
                    return x
        raise ValueError("empty priority queue")

    def erase(self,vertices):
        # Process a complete deletion before inserting any newly eligible vertices.
        erased=set(vertices)
        if not all(self.live[u] for u in erased):
            raise ValueError("already removed")
        affected=set()
        for u in erased:
            if len(self.adj[u])==2:
                self.tainted[self.find(u)]=True
            self.live[u]=False
            self.left-=1
        for u in erased:
            for v in self.adj[u]:
                if self.live[v]:
                    if len(self.adj[v])==2:
                        self.tainted[self.find(v)]=True
                    self.adj[v].remove(u)
                    affected.add(v)
            self.adj[u].clear()
        for v in sorted(affected):
            self.update(v)


def schedule(graph,model,*,audit=False):
    if not supported(model):
        raise ValueError("this compilation only implements the selected boundary head")
    index=BoundaryIndex(graph)
    choices=[]
    while index.left:
        u=index.take()
        if audit:
            scores={v:naive_priority(index.adj,index.live,v)
                    for v in range(len(graph)) if index.live[v]}
            if scores[u]!=max(scores.values()):
                raise ValueError("index disagrees with literal growth")
        choices.append(u)
        index.erase({u}|index.adj[u])
    return choices,dict(activations=index.entries,unions=index.merges)


def compile_program(t,*,model_path=MODEL,audit=False):
    model=json.loads(Path(model_path).read_bytes())
    scalar=t.n==t.m==1
    choices,graph=(scalar_groups if scalar else squares)(t)
    # Check domain membership separately. No cycle labels go to the scorer.
    cycle_blocks(graph)
    sequence,counts=schedule(graph,model,audit=audit)
    p=(scalar_emit if scalar else emit)(t,choices,sequence)
    validate(t,p)
    if len(p["ops"])!=t.direct-len(sequence):
        raise ValueError("cost mismatch")
    return p,dict(choices=choices,selected=sequence,counts=counts)
