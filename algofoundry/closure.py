"""Exact maximum closure for groups of experimental observations.

A term earns nonnegative integer profit once every label in it is paid
for. Unit label costs give a density oracle for nested failure lists.
The low-level API requires integer task and label identifiers. Panel
maps a mixed string and integer alphabet to these internal indices.
This module has no model, experimental log or numeric solver dependency.
"""
from collections import Counter,deque
from fractions import Fraction
from heapq import heappop,heappush


def require(condition,message):
    if not condition:
        raise ValueError(message)


class Network:
    """Blocking flow on the level graph. Use a stack even on long paths."""
    def __init__(self,n):
        self.adj=[[] for _ in range(n)]
        self.to=[]
        self.left=[]

    def add(self,a,b,capacity):
        j=len(self.to)
        self.to.extend((b,a))
        self.left.extend((capacity,0))
        self.adj[a].append(j)
        self.adj[b].append(j+1)
        return j

    def solve(self,s,t):
        total=0
        room,adj,to=self.left,self.adj,self.to
        while True:
            level=[-1]*len(adj)
            level[s]=0
            q=deque([s])
            while q:
                i=q.popleft()
                for e in adj[i]:
                    k=to[e]
                    if room[e] and level[k]==-1:
                        level[k]=level[i]+1
                        q.append(k)
            if level[t]<0:
                return total,{i for i,l in enumerate(level) if l>=0}
            index=[0]*len(adj)
            path=[]
            i=s
            while True:
                if i==t:
                    amount=min(room[e] for e in path)
                    total+=amount
                    for e in path:
                        room[e]-=amount
                        room[e^1]+=amount
                    path.clear()
                    i=s
                while index[i]<len(adj[i]):
                    e=adj[i][index[i]]
                    if room[e] and level[to[e]]==level[i]+1:
                        path.append(e)
                        i=to[e]
                        break
                    index[i]+=1
                else:
                    if not path:
                        break
                    i=to[path.pop()^1]
                    index[i]+=1


def closure(profits,price,scale=1,*,proof=False):
    """Maximize scale*earned - price*labels. Optionally return a flow.

    Source edges pay for lost profits. Label-sink edges pay for purchases.
    A larger-than-total arc from a profit to each prerequisite prevents a
    minimum cut from taking the profit without all the required labels.
    """
    require(type(price) is int and price>=0 and type(scale) is int and scale>0,"integer prices")
    require(all(type(x) is int for group in profits for x in group),"integer labels required")
    items=sorted((tuple(sorted(k)),v*scale) for k,v in profits.items())
    require(all(type(v) is int and v>=0 and len(k)==len(set(k)) for k,v in items),"invalid profits")
    gross=sum(v for _,v in items)
    nodes={a:2+len(items)+i for i,a in enumerate(sorted({x for k,_ in items for x in k}))}
    graph=Network(2+len(items)+len(nodes))
    arcs=[]
    for j,(group,profit) in enumerate(items,2):
        graph.add(0,j,profit)
        for a in group:
            e=graph.add(j,nodes[a],gross+1)
            if proof:
                arcs.append((j-2,a,e))
    for node in nodes.values():
        graph.add(node,1,price)
    fee,reached=graph.solve(0,1)
    keep=frozenset(a for a,index in nodes.items() if index in reached)
    earned=sum(v for group,v in items if keep.issuperset(group))
    require(earned-price*len(keep)==gross-fee,"primal and flow disagree")
    if proof:
        assigned=[(k,a,graph.left[e^1]) for k,a,e in arcs if graph.left[e^1]]
        return gross-fee,keep,assigned
    return gross-fee,keep


def densest(terms,*,single=False):
    """Return the highest gain per fresh label, at exact integer precision.

    Terms are nonempty frozensets of labels, with positive multiplicities.
    The nested-prefix property of a trial is not needed for this subroutine.
    """
    if not terms:
        return frozenset(),0,0
    require(all(t and isinstance(t,frozenset) and type(v) is int and v>0
                for t,v in terms.items()),"need positive terms on nonempty sets")
    require(all(type(x) is int for term in terms for x in term),"integer labels required")
    first=[(-n,next(iter(term))) for term,n in terms.items() if len(term)==1]
    if first:
        neg,a=min(first)
        best,score=frozenset([a]),-neg
    else:
        best,score=frozenset(),0
    if single or len(first)==len(terms):
        return best,score,0
    all_labels=frozenset().union(*terms)
    whole=sum(terms.values())
    if not best or whole*len(best)>score*len(all_labels):
        best,score=all_labels,whole
    calls=0
    while True:
        calls+=1
        surplus,chosen=closure(terms,score,len(best))
        if not surplus:
            return best,score,calls
        count=sum(n for t,n in terms.items() if t<=chosen)
        require(chosen and count*len(best)>score*len(chosen),"stalled density search")
        best,score=chosen,count


def cover(requirements,*,single=False):
    """Buy labels until every rival's required failure count is met.

    requirements[r] is (deficit, {task: sequence of nested prerequisites}).
    Terms on different tasks must use disjoint labels. Already known labels
    and already earned terms are removed by the caller. Only a task just
    chosen can have an increasing best density. All other heap entries
    are upper bounds until recomputed, even if their deficits changed.
    """
    due=[]
    active={}
    owner={}
    for j,(b,parts) in enumerate(requirements):
        require(type(b) is int and 0<b<=sum(map(len,parts.values())),"invalid deficit")
        due.append(b)
        for task,seq in parts.items():
            require(type(task) is int,"integer tasks required")
            prev=frozenset()
            for group in seq:
                require(isinstance(group,frozenset) and group and prev<=group,"non-nested failures")
                for a in group-prev:
                    require(type(a) is int,"integer labels required")
                    require(owner.setdefault(a,task)==task,"labels shared between tasks")
                prev=group
            active.setdefault(task,[]).append((j,seq))
    pending=sum(due)
    initial=pending
    chosen=set()
    steps=[]
    heap=[]
    calls=0

    def quote(task):
        nonlocal calls
        counts=Counter()
        for j,seq in active[task]:
            if due[j]:
                counts.update(seq[:due[j]])
        bundle,gain,n=densest(counts,single=single)
        calls+=n
        if bundle:
            heappush(heap,(-Fraction(gain,len(bundle)),task,len(steps),tuple(sorted(bundle)),gain))

    for task in active:
        quote(task)
    while pending:
        require(heap,"no positive single-label move" if single else "no feasible move")
        _,task,at,labels,gain=heappop(heap)
        if at<len(steps):
            quote(task)
            continue
        bought=frozenset(labels)
        require(chosen.isdisjoint(bought),"repurchased label")
        chosen.update(bought)
        nxt=[]
        freed=0
        for j,seq in active[task]:
            if due[j]:
                new=[]
                for group in seq:
                    rest=group-bought
                    if rest:
                        new.append(rest)
                    else:
                        due[j]-=1
                        freed+=1
                        if not due[j]:
                            break
                if new and due[j]:
                    nxt.append((j,new))
        require(freed==gain and gain>0,"mismatch in paid progress")
        pending-=gain
        steps.append((task,labels,gain,pending))
        active[task]=nxt
        if nxt and pending:
            quote(task)
    return chosen,dict(demand=initial,rounds=len(steps),flows=calls,steps=steps)
