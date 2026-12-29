"""Change as little probability as possible to meet a worst-case regret budget.

All decisions use exact fractions. Costs refer to the best known program after
one purchase. No learned score or hidden price is used to choose the limit.
"""
from fractions import Fraction as F
from math import lcm
from algofoundry.response_regret import _distribution, _game, bounds, risk
from algofoundry.response_search import actions, after, compile_program, key, order, require


def deterministic(free, intervals):
    """Return the best deterministic row, then the worst regret of each row."""
    g,d,_ = _game(free,intervals)
    if not g:
        return None,{}
    largest = max(g,key=g.get)
    second = max((v for t,v in g.items() if t!=largest),default=0)
    costs = {i:max(0,(second if i==largest else g[largest])-d[i]) for i in g}
    return min(g,key=lambda i:(costs[i],-g[i],-i)),costs


def _feasible(g,d,a,limit):
    """Feasible total mass s on rows with a guaranteed gain, or an empty set."""
    zero,one = F(0),F(1)
    lo = zero if 0 in d.values() else one
    hi = one if 1 in d.values() else zero
    knots = sorted({zero,one}|{v-limit for v in g.values() if zero<v-limit<one})
    require(len(knots)<=3,"costs must be integers")

    def slack(s):
        # A mandatory minimum for each coordinate leaves this much free mass.
        totals = [1-s,s]
        for i in g:
            if g[i]>limit+s:
                totals[d[i]] -= (g[i]-limit-s)/a[i]
        return totals

    pieces = []
    for left,right in zip(knots,knots[1:]):
        start,end = max(lo,left),min(hi,right)
        for x,y in zip(slack(left),slack(right),strict=True):
            if x<0 and y<0:
                break
            if x<0 or y<0:
                cross = left+(right-left)*x/(x-y)
                if x<0:
                    start = max(start,cross)
                else:
                    end = min(end,cross)
        else:
            if start<=end:
                pieces.append((start,end))
    require(bool(pieces),"no distribution meets that regret limit")
    return pieces[0][0],pieces[-1][1]


def _select(values,k):
    """Deterministic kth element. Only groups of bounded size are sorted."""
    while len(values)>25:
        medians=[]
        for start in range(0,len(values),5):
            block=sorted(values[start:start+5])
            medians.append(block[len(block)//2])
        pivot=_select(medians,len(medians)//2)
        left=[v for v in values if v<pivot]
        if k<len(left):
            values=left
            continue
        right=[v for v in values if v>pivot]
        if k<len(values)-len(right):
            return pivot
        k-=len(values)-len(right)
        values=right
    return sorted(values)[k]


def _threshold(items,anchor=None):
    """Weighted upper quantile or the root of s=anchor+sum w*(beta-s)_+."""
    mass=F(1)
    total=anchor
    while items:
        pivot=_select([x for x,w in items],len(items)//2)
        above=[(x,w) for x,w in items if x>pivot]
        weight=sum((w for x,w in above),F(0))
        tied=sum(w for x,w in items if x==pivot)
        if anchor is None:
            if weight>=mass:
                items=above
                continue
            if weight+tied>=mass:
                return max(F(0),pivot)
            mass-=weight+tied
        else:
            moment=sum((x*w for x,w in above),F(0))
            if pivot*(mass+weight)<total+moment:
                items=above
                continue
            total+=moment+pivot*tied
            mass+=weight+tied
        items=[(x,w) for x,w in items if x<pivot]
    return F(0) if anchor is None else total/mass


def project(free, intervals, proposal, limit):
    """Project a rational distribution in total variation. Return the nearest law.

    The projection takes O(m) rational operations given m intervals.
    For arbitrary policies there may be several equally close distributions.
    """
    g,d,a = _game(free,intervals)
    _distribution(proposal,g)
    require(type(limit) in (int,F) and limit>=0,"expected a nonnegative rational limit")
    limit = F(limit)
    if not g or risk(free,intervals,proposal)<=limit:
        return dict(proposal)
    lo,hi = _feasible(g,d,a,limit)
    s0 = sum((proposal[i] for i in g if d[i]),F(0))
    beta = {i:g[i]-limit-a[i]*proposal[i] for i in g}
    groups = [[i for i in g if d[i]==k] for k in (0,1)]
    cross = _threshold([(beta[i],F(1,a[i])) for i in groups[1]],s0)
    median = _threshold([(beta[i],F(1,a[i])) for i in groups[0]])
    s = min(hi,max(lo,cross,median))
    mandatory = {i:max(F(0),(g[i]-limit-s)/a[i]) for i in g}
    law = {i:max(mandatory[i],proposal[i]) for i in g}
    for rows,total in zip(groups,(1-s,s),strict=True):
        excess = sum((law[i] for i in rows),F(0))-total
        if excess<0:
            winner = max(rows,key=lambda i:(proposal[i],g[i],i))
            law[winner] -= excess
        elif excess>0:
            # Remove excess proportionally from slack above the mandatory masses.
            room = sum(law[i]-mandatory[i] for i in rows)
            require(room>=excess,"insufficient slack")
            for i in rows:
                law[i] -= (law[i]-mandatory[i])*(excess/room)
    require(risk(free,intervals,law)<=limit,"missed regret limit")
    return law


def sample(law,rng):
    """One exact draw using an object with a uniform randrange method."""
    _distribution(law,law)
    require(bool(law),"empty distribution")
    scale = lcm(*(p.denominator for p in law.values()))
    r = rng.randrange(scale)
    require(type(r) is int and 0<=r<scale,"invalid sample")
    for i,p in sorted(law.items()):
        r -= p.numerator*(scale//p.denominator)
        if r<0:
            return i
    raise ArithmeticError("invalid total mass")


def design(terminal, inspect, policy, rng, cap=59, limit=None):
    """Deploy a learned ranking under an exact regret bound on one purchase.

    The default limit is the best worst-case regret of a deterministic choice.
    This convention supplies row zero for free, as in the prospective panel.
    Returns (program, proposed row, purchased row, sampling distribution).
    """
    free,I = bounds(terminal,cap)
    initial,candidates = actions(terminal,cap)

    def improve(base,t,row):
        trials = [(cost,a.p,u) for a in candidates if a.time==t and a.lower<base.reads
                  for cost,u in [after(a,row)]]
        if trials:
            cost,p,u = min(trials)
            if cost<base.reads:
                return compile_program(terminal,p,t,u,row)
        return base

    prior = improve(initial,0,[1])
    require(prior.reads==free,"different baseline")
    ranking = key(policy)
    if not I:
        if limit is not None:
            project(free,I,{},limit)
        return prior,None,None,{}
    live = [a for a in candidates if a.time in I and a.lower<free]
    target = order(live,ranking)[0]
    proposal = {j:F(int(j==target)) for j in I}
    if limit is None:
        limit = min(deterministic(free,I)[1].values())
    law = project(free,I,proposal,limit)
    chosen = sample(law,rng)
    return improve(prior,chosen,inspect(chosen)),target,chosen,law
