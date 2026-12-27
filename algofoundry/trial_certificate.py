"""Compute the smallest hindsight evidence for an exact experiment.

Use valid clauses from the current challenger, then ask for a smallest
hitting set. Neither the teacher nor the price table is available to
the deployment policy.
"""
from .center_fit import pair
from .two_attempts import require


def hitting(clauses,cache,limit):
    """A transversal of minimum cardinality, with two elementary reductions.

    Solve disconnected sets of clauses separately. At a branch restricted
    to a single clause, skip a letter whose clauses are a subset of those
    covered by another letter available in this branch.
    """
    if not clauses:
        return frozenset()
    if clauses in cache:
        return cache[clauses]
    if len(cache)>limit:
        raise RuntimeError("exact cover state budget")
    covers={}
    for c in clauses:
        for a in c:
            covers.setdefault(a,set()).add(c)
    root=min(clauses,key=lambda c:(len(c),sorted(c)))
    work=list(root)
    component={root}
    while work:
        for c in covers[work.pop()]-component:
            component.add(c)
            work.extend(c)
    if len(component)<len(clauses):
        answer=hitting(frozenset(component),cache,limit)|hitting(clauses-component,cache,limit)
    else:
        best=None
        seen=[]
        for a in sorted(root,key=lambda x:(-len(covers[x]),x)):
            if any(covers[a]<=s for s in seen):
                continue
            option=hitting(clauses-covers[a],cache,limit)|{a}
            if best is None or len(option)<len(best):
                best=option
            seen.append(covers[a])
        answer=best
    cache[clauses]=answer
    return answer


def evidence(ep,limit=50000):
    """Optimize over failures. All terminal successes are independently required."""
    truth=ep.offer(frozenset(ep.bad))
    needed=set()
    for i,r in enumerate(ep.rows):
        for j in pair(r,truth.guide.select(r["features"])):
            if (i,j) not in ep.bad:
                break
            needed.add((i,j))
    require(len(needed)==truth.value,"terminal loss")
    clauses=frozenset()
    cache={}
    certificate=[]
    while True:
        trial=hitting(clauses,cache,limit)|needed
        node=ep.offer(trial)
        if not node.failures:
            require(node==truth,"incorrect canonical fit")
            return dict(minimum=len(trial)+len(node.successes),successes=node.successes,
                        failures=sorted(trial),cuts=certificate,states=len(cache))
        require(node.guide!=truth.guide,"incomplete mandatory disclosure")
        # Shrink one obstruction. Test with every failure disclosed
        # outside the cut. When adding back a letter still defeats the
        # fit, save the new witness and discard that letter.
        cut=frozenset(node.failures)
        all_bad=frozenset(ep.bad)
        for item in sorted(cut):
            if len(cut)==1:
                break
            smaller=cut-{item}
            candidate=ep.offer(all_bad-smaller)
            if candidate.failures:
                cut=smaller
                node=candidate
        require(cut and not any(c<=cut for c in clauses),"invalid price cut")
        clauses=frozenset(c for c in clauses if not cut<c)|{cut}
        certificate.append(dict(guide=node.guide.export(),cut=sorted(cut)))
