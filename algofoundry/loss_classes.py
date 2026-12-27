"""Exact task-level loss classes of split policies over integer intervals.

One digit per task, in base four. Labels are in {0,1,2}. Every source
box comprises a descriptor threshold and two independent action sets.
Only the actually supplied task tables enter the calculation.
"""
from collections import Counter, defaultdict


def check(ok,why):
    if not ok:
        raise ValueError(why)


def cells(rows, spans):
    """Multiplicity of each loss word, sweeping changes of the active actions."""
    words = Counter()
    for g,lo,hi in spans:
        check(0<=lo<=hi, "empty action")
        changes = defaultdict(int)
        for i,row in enumerate(rows):
            cursor = lo
            for left,right,cost in row["loss"][g]:
                a,b = max(lo,left),min(hi,right)
                if b<a:
                    continue
                check(a==cursor and type(cost) is int and 0<=cost<=2, "loss partition")
                changes[a] += cost << (2*i)
                changes[b+1] -= cost << (2*i)
                cursor=b+1
            check(cursor==hi+1,"incomplete loss table")
        last = lo
        word = 0
        for t in sorted(changes):
            if t>last:
                words[word]+=t-last
            word+=changes[t]
            last=t
        check(word==0 and last==hi+1, "unclosed interval")
    return words


def project(words, mask):
    selected = Counter()
    for code,mass in words.items():
        selected[code & mask] += mass
    return selected


def losses(word,n):
    return tuple((word>>(2*i)) & 3 for i in range(n))


def distribution(rows,model):
    """Return counters by full loss word, first all cuts, then midpoint cuts."""
    n = len(rows)
    check(n and len(set(r["key"] for r in rows))==n, "empty or duplicate tasks")
    whole = (1<<(2*n))-1
    total = cells(rows, model["fixed"])
    middle = total.copy()
    memo = {}
    def choices(spans):
        key = tuple(map(tuple,spans))
        if key not in memo:
            memo[key] = cells(rows,spans)
        return memo[key]
    for box in model["boxes"]:
        a,b = box["cut"]
        check(a<=b, "reversed cut")
        # The source gap is [a, b+1). The trained code floors the mean
        # of the adjacent descriptor values a and b+1.
        pivot = (a+b+1)//2
        events = defaultdict(int,{a:0,b+1:0})
        for i,row in enumerate(rows):
            t = row["features"][box["feature"]]
            if t<=b:
                events[max(a,t)] |= 3 << (2*i)
        mask = 0
        points = sorted(events)
        for start,stop in zip(points,points[1:]):
            mask |= events[start]
            first = project(choices(box["low"]), mask)
            second = project(choices(box["high"]), whole^mask)
            for left,x in first.items():
                for right,y in second.items():
                    word = left | right
                    total[word] += x*y*(stop-start)
                    if start<=pivot<stop:
                        middle[word] += x*y
    check(sum(total.values())==model["all_cuts"] and sum(middle.values())==model["midpoints"],
          "different number of source encodings")
    return total,middle
