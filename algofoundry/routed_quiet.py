"""Decode a marked event with partial information about quiet channels.

The instrument must be solvable on *all* assignments and the particular
observation must be legal. Bit zero denotes the marked event. An observed
nonquiet symbol comes with a list of all event subsets that can produce
it. The only way to find out whether a nonempty subset can produce the
quiet symbol is a Boolean callback. No query or row is retained across calls.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.routed import require

DIGEST = "c139c6a520c4e6538b708353d29119c8819e87665b9a17b002c42391c62b7b9f"


@dataclass(frozen=True)
class Answer:
    site: int
    questions: int       # distinct calls to the silence oracle
    order: int           # largest cardinality asked, zero if no call
    joins: int           # attempted disjoint unions on the nonquiet sites
    reason: str


def signatures(n, readings, blank, causes):
    require(type(n) is int and n>=2, "at least two events")
    sites = tuple(readings)
    require(len(sites)>=max(3,n), "need at least three sites and as many as events")
    active = [(i,x) for i,x in enumerate(sites) if x is not blank and x!=blank]
    require(1<=len(active)<=n,"invalid count of active sites")
    if len(active)==1:
        return {active[0][0]:()}
    seen = {}
    rows = {}
    for i,x in active:
        if x not in seen:
            options = tuple(causes(x))
            require(options and all(type(m) is int and 0<m<(1<<n) for m in options),
                    "expected nonempty subsets of events")
            seen[x] = tuple(sorted(set(options)))
        rows[i] = seen[x]
    return rows


def combine(rows):
    """A disjoint assignment for every reachable union of visible causes.

    If two paths to one union give different winners, neither can have
    a legal completion. Otherwise that completion would prove ambiguity.
    """
    paths = {0:None}
    joins = 0
    for site,options in sorted(rows.items(),key=lambda p:len(p[1])):
        following = {}
        for used,winner in paths.items():
            for mask in options:
                joins += 1
                if not used & mask:
                    following.setdefault(used|mask,site if mask&1 else winner)
        paths = following
    return paths, joins


class Covers:
    """Can an unassigned set be partitioned into groups that emit silence?"""
    def __init__(self, silent):
        self.silent = silent
        self.answers = {}
        self.memo = {0:True}

    def possible(self, group):
        # Each frame tries parts containing the highest bit of its group.
        # Descending submask enumeration visits these first. Use an explicit
        # stack to avoid a dependence on the interpreter's recursion limit.
        stack = [] if group in self.memo else [(group,group)]
        while stack:
            full,part = stack[-1]
            if part.bit_length()<full.bit_length():
                self.memo[full] = False
                stack.pop()
                continue
            if part not in self.answers:
                result = self.silent(part)
                require(type(result) is bool, "silence oracle must return bool")
                self.answers[part] = result
            if self.answers[part]:
                rest = full^part
                if rest not in self.memo:
                    stack.append((rest,rest))
                    continue
                if self.memo[rest]:
                    self.memo[full] = True
                    stack.pop()
                    continue
            stack[-1] = full,(part-1)&full
        return self.memo[group]


def resolve(n, rows, silent, *, budget, guess=None, infer=False):
    """Check only completions able to contradict the fallback."""
    paths,joins = combine(rows)
    missing = (1<<n)-1
    threshold = n-len(rows)-budget-1
    candidates = sorted(((missing^mask).bit_count(),missing^mask,site)
                        for mask,site in paths.items() if site is not None)
    if infer:
        # Independent symbolic control. Every assignment with at most
        # one excess nonquiet event gives the same winner, if any exists.
        guess = next((i for count,_,i in candidates if count>threshold),None)
    cache = Covers(silent)
    def answer(site,reason):
        return Answer(site,len(cache.answers),max(map(int.bit_count,cache.answers),default=0),
                      joins,reason)
    for count,subset,site in candidates:
        if count>threshold:
            break
        if site!=guess and cache.possible(subset):
            return answer(site,"completion")
    require(guess is not None,"no legal completion")
    return answer(guess,"fallback")


@dataclass(frozen=True)
class Rule:
    """Only the released parameters and the stated controls are certified."""
    terms: tuple
    budget: int

    def score(self, options):
        present = {(mask.bit_count(),mask&1) for mask in options}
        return sum(w for size,marked,w in self.terms if (size,marked) in present)

    def explain(self,n,readings,blank,causes,silent):
        rows = signatures(n,readings,blank,causes)
        if len(rows)==1:
            return Answer(next(iter(rows)),0,0,0,"single")
        scores = {site:self.score(opts) for site,opts in rows.items()}
        best = max(scores,key=scores.get)
        if n-len(rows)<=self.budget:
            require(sum(v==scores[best] for v in scores.values())==1,"no strict local winner")
            return Answer(best,0,0,0,"local")
        return resolve(n,rows,silent,budget=self.budget,guess=best)

    def select(self,n,readings,blank,causes,silent):
        return self.explain(n,readings,blank,causes,silent).site


def load(path="model/routed-quiet.json"):
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest()==DIGEST,"unexpected quiet model")
    record = json.loads(raw)
    return Rule(tuple(map(tuple,record["terms"])),record["budget"])


def exhaustive(n,readings,blank,causes,silent,*,sparse=False):
    """Exact controls with the same union search and no learned score.

    The sparse control falls back to a visible explanation with at most
    one excess event. The full control tests residuals of every size.
    """
    rows = signatures(n,readings,blank,causes)
    if len(rows)==1:
        return Answer(next(iter(rows)),0,0,0,"single")
    return resolve(n,rows,silent,budget=1 if sparse else -1,infer=sparse)


if __name__=="__main__":
    # The same two readings. The third site changes the answer.
    decoder = load()
    options = {1:(2,11),5:(4,5),8:(8,15)}
    for row in ((1,5,0,0),(1,5,8,0)):
        response = decoder.explain(4,row,0,options.__getitem__,lambda m:False)
        print(row,response)
