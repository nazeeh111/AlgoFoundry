"""Sharp two-policy contrasts under a common, fixed, unknown tie order.

Scores can change arbitrarily with the disclosed *failures*. If a
successful query cannot change any score or unlock another offer then
only the failure order and simple conditions on each success matter.
This is an offline sensitivity calculation. It uses all the true labels.
"""
from dataclasses import dataclass
from functools import lru_cache
from .center_fit import pair
from .trial_priority import dot
from .two_attempts import require


@dataclass
class Trace:
    failures:tuple
    precedes:frozenset
    forced:frozenset
    when:dict


class Orders:
    def __init__(self,ep):
        self.ep=ep
        self.items=tuple(sorted(ep.vectors))
        self.scores={}

    def step(self,actor,bad):
        key=actor,bad
        if key not in self.scores:
            ep=self.ep
            cur=ep.offer(bad)
            scores={}
            def outputs(g):
                return [pair(row,g.select(row["features"])) for row in ep.rows]
            live=outputs(cur.guide)
            for item in cur.failures+cur.successes:
                if actor=="impact":
                    after=ep.offer(bad|{item})
                    moved=sum(i!=j for i,j in zip(live,outputs(after.guide),strict=True))
                    scores[item]=(after.value,moved,-ep.vectors[item][13])
                else:
                    scores[item]=dot(ep.vectors[item],actor)
            self.scores[key]=cur,scores
        return self.scores[key]

    def traces(self,actor):
        def walk(prior,hard,forced,when):
            node,score=self.step(actor,frozenset(prior))
            if not node.failures:
                charged=forced|frozenset(node.successes)
                yield Trace(prior,hard,charged,{s:t for s,t in when.items() if s not in charged})
                return
            high=max(score[f] for f in node.failures)
            pool=tuple(f for f in node.failures if score[f]==high)
            paid=forced|frozenset(s for s in node.successes if score[s]>high)
            for pick in pool:
                ties=when.copy()
                for s in node.successes:
                    if s not in paid and score[s]==high:
                        ties[s]=ties.get(s,frozenset())|{pick}
                edges=hard|frozenset((pick,f) for f in pool if f!=pick)
                yield from walk(prior+(pick,),edges,paid,ties)
        return walk((),frozenset(),frozenset(),{})

    def replay(self,actor,order):
        """Literal query loop with one shared tie order."""
        rank={k:i for i,k in enumerate(order)}
        require(len(order)==len(rank) and set(rank)==set(self.items),"not a permutation")
        known=set()
        bad=frozenset()
        seq=[]
        while True:
            node,priority=self.step(actor,bad)
            active=[j for j in priority if j not in known]
            if not active:
                return seq
            high=max(priority[j] for j in active)
            pick=min((j for j in active if priority[j]==high),key=rank.__getitem__)
            known.add(pick)
            seq.append(pick)
            if pick in node.failures:
                bad=bad|{pick}

    def compare(self,a,b):
        """Maximize cost(a)-cost(b), then the opposite, under shared ties."""
        fs=list(self.traces(a))
        gs=list(self.traces(b))
        def maximum(u,v,xs,ys):
            top=None
            compatible=0
            for x in xs:
                for y in ys:
                    result=contrast(x,y)
                    if result is None:
                        continue
                    compatible+=1
                    score,order=result
                    if top is None or score>top[0]:
                        top=score,order
            require(top is not None,"no compatible traces")
            score,order=top
            order=list(order)+sorted(set(self.items)-set(order))
            first=self.replay(u,order)
            second=self.replay(v,order)
            require(score==len(first)-len(second),"extremum not realized")
            return dict(first=len(first),second=len(second),delta=score,order=order,compatible=compatible)
        hi=maximum(a,b,fs,gs)
        lo=maximum(b,a,gs,fs)
        require(hi["compatible"]==lo["compatible"] and hi["delta"]>=-lo["delta"],"bad endpoints")
        return dict(positive=hi,negative=lo,traces=[len(fs),len(gs)])


def last_first(arcs,wants):
    """Maximize satisfied conditions 'vertex precedes at least one of targets'.

    Each vertex has at most one soft condition and any number of hard
    successors. Peel a hard sink if its soft condition is already met.
    At a dead end branch on the last remaining vertex. Work backward.
    """
    nodes=set(wants)
    for x,y in arcs:
        nodes.update((x,y))
    for targets in wants.values():
        nodes.update(targets)
    hard={x:set() for x in nodes}
    for x,y in arcs:
        hard[x].add(y)

    @lru_cache(None)
    def solve(todo):
        suffix=[]
        gain=0
        while todo:
            choices=[]
            for x in sorted(todo):
                if not hard[x].isdisjoint(todo):
                    continue
                if x not in wants or not wants[x]<=todo:
                    gain+=int(x in wants)
                    suffix.append(x)
                    todo=todo-{x}
                    break
                choices.append(x)
            else:
                if not choices:
                    return None
                best=None
                for y in choices:
                    sub=solve(todo-{y})
                    if sub is not None and (best is None or sub[0]>best[0]):
                        best=(sub[0],sub[1]+(y,))
                if best is None:
                    return None
                return gain+best[0],best[1]+tuple(reversed(suffix))
        return gain,tuple(reversed(suffix))
    result=solve(frozenset(nodes))
    solve.cache_clear()
    return result


def contrast(a,b):
    """Two fixed failure traces, one common priority refinement."""
    hard=set(a.precedes|b.precedes)
    wants={}
    value=len(a.failures)-len(b.failures)+len(a.forced)-len(b.forced)
    for s,T in a.when.items():
        if s in b.when:
            # It pays to place s after every B-trigger but before
            # at least one A-trigger. Last always gives a tie on s.
            wants[s]=T
        else:
            # B either always pays or never pays. Put s first.
            value+=1
            hard.update((s,x) for x in T)
    for s,T in b.when.items():
        hard.update((x,s) for x in T)
    solution=last_first(hard,wants)
    if solution is None:
        return None
    return value+solution[0],solution[1]
