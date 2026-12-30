"""Replay counterfactual verifier orders by counting linear extensions.

No branch search from the sensitivity analysis is imported. Under a fixed
ordering, each failed response must precede every other failed direction
at that proposal. Count all such orders, including isolated vertices by
cancellation. Check coverage and the registered path on every instrument.
"""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from math import factorial
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.quiet_game import load, read, DELTA, check
from verification.quiet_panel import NAMES, ROOT, orders, priority, satisfying, passing
from verification.quiet_prior import ACTIONS, lessons, positive
from verification.routed_quiet import read as course

ORIGINAL = ("after3","after4","last","frequency","memory")
COMPILED = ("game_trained","game_frequency","game_simple")
ALL = (1<<len(ACTIONS))-1
DATA = Path("results/routed/game-orders.zlib")
EXPECTED = "7b64d9711a184f32e7d82c544aa0032205907d7da86c3d85ccc21b3b454bd412"


def mass(edges):
    """Fraction of orders in which every required directed edge points forward."""
    labels = sorted({v for edge in edges for v in edge})
    predecessors = [0]*len(labels)
    for earlier,later in edges:
        predecessors[labels.index(later)] |= 1<<labels.index(earlier)
    @lru_cache(None)
    def extensions(todo):
        if not todo:
            return 1
        return sum(extensions(todo^(1<<i)) for i,mask in enumerate(predecessors)
                   if todo>>i&1 and not mask&todo)
    result = Fraction(extensions((1<<len(labels))-1),factorial(len(labels)))
    extensions.cache_clear()
    return result


def primaries():
    prior = json.loads((ROOT/"exposed.json").read_bytes())
    known = {frozenset(v) for section in prior.values() for v in section}
    records = (ROOT/"attempt.jsonl").read_bytes().splitlines()[1:]
    for i,item in enumerate(records,1):
        actual = json.loads(item)
        key = frozenset(actual["feedback"])
        yield i,actual,bool(actual["solutions"] and key not in known)
        known.add(key)


def verify(records,upper):
    check(set(records["replay"])==set(COMPILED),"missing game report")
    indexes = {v:i for i,v in enumerate(ACTIONS)}
    initial = (1<<len(upper["menu"]))-1
    masks = {d:int(m,16) for d,m in upper["replies"]}
    policies = {"game_"+name:{int(m,16):indexes[tuple(w)] for m,h,w in rows}
                for name,rows in upper["policies"].items()}
    train = {ds for block in lessons(course()[1]) for _,ds in block}
    memory = [(frozenset(ds),satisfying(ds)) for ds in train]
    ranking = orders()
    names = ORIGINAL+COMPILED
    totals = {name:[0,0,0,0,0,Fraction()] for name in names}
    counts = Counter()
    subjects = iter(records["primary"])
    for i,book,included in primaries():
        ds = book["feedback"]
        for tag in COMPILED:
            state = initial
            transcript = []
            for _ in range(7):
                j = policies[tag][state]
                failed = next((d for d in ds if not positive(ACTIONS[j],DELTA[d])),None)
                transcript.append([j,failed])
                if failed is None:
                    break
                state &= masks.get(failed,0)
                if not state:
                    break
            check((failed is None)==bool(book["solutions"]) and (not state or failed is None),
                  "incorrect solver decision")
            check(transcript==records["replay"][tag][i-1],"wrong game path")
            counts[tag] += len(transcript)
        if not included:
            continue
        s = next(subjects)
        check(s["id"]==i and set(s)==set(names)|{"id"},"cohort")
        for tag in names:
            paths = s[tag]
            costs = []
            weight = mean = Fraction()
            seen = set()
            fixed = records["replay"][tag][i-1] if tag in COMPILED else book["runs"][NAMES.index(tag)][1]
            check(any(path==fixed for path,_,_ in paths),"missing fixed path")
            for path,num,den in paths:
                choices = tuple(reply for _,reply in path)
                check(len(path)<=8 and choices not in seen and choices[-1] is None,"duplicate path")
                seen.add(choices)
                errors,precedence = set(),set()
                state,available = initial,ALL
                for n,(j,reply) in enumerate(path,1):
                    actual = policies[tag][state] if tag in COMPILED else priority(
                        tag,available,errors,ranking,memory)
                    check(actual==j,"off-policy action")
                    rejected = {d for d in ds if not positive(ACTIONS[j],DELTA[d])}
                    if n==len(path):
                        check(not rejected,"false terminal")
                        break
                    check(reply in rejected,"false error")
                    precedence.update((reply,x) for x in rejected-{reply})
                    errors.add(DELTA[reply])
                    available &= passing(DELTA[reply])
                    state &= masks.get(reply,0)
                p = mass(precedence)
                check(p>0 and p==Fraction(num,den),"order weight")
                weight += p
                mean += p*len(path)
                costs.append(len(path))
            # A deterministic policy has disjoint reply transcripts. If
            # their positive masses sum to one, no ordering is missing.
            check(weight==1,"uncovered order")
            row = totals[tag]
            row[0] += len(paths)
            row[1] += min(costs)==1
            row[2] += len(set(costs))>1
            row[3] += min(costs)
            row[4] += max(costs)
            row[5] += mean
    check(next(subjects,None) is None and len(records["primary"])==42,"extra subject")
    check(set(records["totals"])==set(names) and all(len(v)==128 for v in records["replay"].values()),
          "extra paths")
    for tag,row in totals.items():
        check(row[:5]+[row[5].numerator,row[5].denominator]==records["totals"][tag],"report")
        print(tag,"min",row[3],"mean",str(row[5]),"max",row[4])
    print("Matched full-panel submissions",dict(counts))
    print("Checked",sum(row[0] for row in totals.values()),"complete transcripts")


if __name__=="__main__":
    verify(load(DATA,EXPECTED),read()[0])
