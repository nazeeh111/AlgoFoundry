"""Stand-alone proofs for the two query optima. Standard library only.

No search, learning, testing or deployment imports. Construct possible
inequalities component by component for the upper bound. Reconstruct the
four-event witnesses from site assignments for the lower bounds.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import zlib

TARGET = "dbcf45dca98375761477faff7eeeaa8b0f417413c47adaeeabee078039a112d6"
CERTIFICATE = "b5d1cf732a7e41cfb11f2e235d07c7768b71d19c8ab6284c77d1760fb591548d"
DELTA = tuple(product(range(-1,2),repeat=6))
# A primitive member of this cube has a coordinate of absolute value one.
LIBRARY = tuple(w for w in product(range(-2,3),repeat=6) if 1 in map(abs,w))
PRIVATE = tuple(w for w in LIBRARY if w[0]>max(w[1],w[3],w[5]) and
                w[2]>max(w[1],w[3]) and w[4]>w[1])
UNIVERSE = (1<<len(PRIVATE))-1


def check(ok,message):
    if not ok:
        raise ArithmeticError(message)


def load(path,digest):
    reader = zlib.decompressobj()
    raw = reader.decompress(Path(path).read_bytes(),300000)
    check(reader.eof and not reader.unconsumed_tail and not reader.unused_data and
          sha256(raw).hexdigest()==digest,"changed certificate")
    return json.loads(raw)


def read():
    return (load("model/quiet-game.zlib",TARGET),
            load("results/routed/game-witnesses.zlib",CERTIFICATE))


def vector(mask):
    return tuple((mask>>i)&1 for i in range(6))


def action(w):
    check(len(w)==6 and all(type(x) is int for x in w) and tuple(w) in PRIVATE,"invalid proposal")
    return tuple(w)


@lru_cache(None)
def accepts(d):
    v = DELTA[d]
    return sum(1<<i for i,w in enumerate(PRIVATE)
               if sum(a*b for a,b in zip(v,w,strict=True))>0)


def solutions(codes):
    available = UNIVERSE
    for code in codes:
        available &= accepts(code)
    return available


def potential(w):
    """Over-approximate one successful program's possible requirements.

    The minimum subset size on each side suffices to determine the
    strongest necessary comparison with a private symbol.
    """
    high,low = {},{}
    for flag in range(1,64):
        x = vector(flag)
        marked = next((i for i in range(1,4) if x[2*i-2]),4)
        other = next((i for i in range(1,4) if x[2*i-1]),4)
        if marked==1 and other<4:
            continue
        score = sum(a*b for a,b in zip(w,x,strict=True))
        if any(score<=w[2*j-1] for j in range(1,5-marked)):
            continue
        if any(score>=w[2*j-2] for j in range(1,5-other)):
            continue
        if marked<4:
            high[x] = marked,score
        if other<4:
            low[x] = other,score
    out = set()
    for x,(a,upper) in high.items():
        for y,(b,lower) in low.items():
            if a+b<=4 and upper>lower and not (x[1] and y[2]):
                out.add(sum((1+s-t)*3**(5-i) for i,(s,t) in enumerate(zip(x,y,strict=True))))
    return frozenset(out)


def upper(proof):
    menu = list(map(action,proof["menu"]))
    check(len(menu)==len(set(menu))==75,"menu size")
    profiles = {w:potential(w) for w in PRIVATE}
    maximal = {row for row in profiles.values() if not any(row<z for z in profiles.values())}
    check(len(maximal)==75 and {profiles[w] for w in menu}==maximal,"incomplete menu")
    for v in profiles.values():
        check(any(v<=m for m in maximal),"uncovered class")
    words = set().union(*maximal)
    carriers = {d:sum(1<<j for j,w in enumerate(menu) if d in profiles[w]) for d in words}
    check(proof["replies"]==[[d,format(v,"x")] for d,v in sorted(carriers.items())],
          "incorrect reply masks")
    check(len(words)==197 and len(set(profiles.values()))==347,"classifier dimensions")
    print("Covered all",len(PRIVATE),"private-compatible programs with",len(menu),"sets")
    check(set(proof["policies"])=={"simple","trained","frequency"},"missing policies")
    for name,rows in proof["policies"].items():
        policies = {}
        for key,h,w in rows:
            check(type(h) is int and 1<=h<=7,"invalid height")
            policies[int(key,16)] = h,PRIVATE.index(action(w))
        root = (1<<len(menu))-1
        check(len(policies)==len(rows) and policies[root][0]==7,"bad root")
        visited,stack = {root},[root]
        branches = 0
        for state in stack:
            height,j = policies[state]
            for d,mask in carriers.items():
                if accepts(d)>>j&1:
                    continue
                child = state & mask
                if child:
                    branches += 1
                    check(child in policies and policies[child][0]<height,"unsafe continuation")
                    if child not in visited:
                        visited.add(child)
                        stack.append(child)
        check(visited==set(policies),"unreachable policy state")
        print(name,len(visited),"states",branches,"nonempty reply branches")
    return menu


def concrete(groups):
    """Every nonempty subset has its own extra private symbol.

    Place the four events on four sites. Keep the feature words of all
    nonquiet symbols at occupied sites. Marked and rival emissions vary
    independently. Every comparison here also has a legal completion.
    """
    labels = [(mask,) for mask in range(1,16)]+[tuple(q) for q in groups]
    flags = {m:set() for m in range(16)}
    for choices in labels:
        check(choices and tuple(sorted(set(choices)))==choices and
              all(type(m) is int and 1<=m<=15 for m in choices),"unavailable cause")
        word = tuple(int(any(m.bit_count()==i and m%2==b for m in choices))
                     for i in (1,2,3) for b in (1,0))
        for m in choices:
            flags[m].add(word)
    pairs = set()
    for sites in product(range(4),repeat=4):
        used = [0]*4
        for i,j in enumerate(sites):
            used[j] |= 1<<i
        for j in range(4):
            if j!=sites[0]:
                pairs.update(product(flags[used[sites[0]]],flags[used[j]]))
    return frozenset(DELTA.index(tuple(a-b for a,b in zip(x,y,strict=True))) for x,y in pairs)


def lower(proof,menu):
    books = proof["books"]+proof["extra"]
    sets = [concrete(groups) for groups in books]
    hit = list(map(solutions,sets))
    # No nonempty cause can be quiet in these instruments. A positive
    # solution therefore gives a correct decoder on all four-event arrays.
    check(all(hit),"witness has no valid program")
    check(len(proof["menu"])==len(menu)==75,"wrong packing size")
    covered = 0
    sizes = Counter()
    for w,i in zip(menu,proof["menu"],strict=True):
        check(type(i) is int and 0<=i<len(books) and hit[i]>>PRIVATE.index(w)&1,"no assigned hit")
        check(not covered&hit[i],"overlapping solution sets")
        covered |= hit[i]
        sizes[hit[i].bit_count()] += 1
    print("Mutually exclusive witnesses by solution count",dict(sizes))

    common = sets[:len(proof["books"])]
    height = [0]*len(common)
    paths = [1]*len(common)
    parents = set()
    for node in proof["nodes"]:
        values = []
        for d,j in node:
            check(type(j) is int and 0<=j<len(common) and type(d) is int and d in common[j],
                  "unavailable counterexample")
            parents.add(j)
            values.append(j)
        check(values and not solutions(d for d,_ in node),"uncovered proposal")
        # A parent edge can cite this subproof only if every descendant
        # instrument contains the reply on that edge.
        common.append(frozenset.intersection(*(common[j] for j in values)))
        height.append(1+min(height[j] for j in values))
        paths.append(sum(paths[j] for j in values))
    root = proof["root"]
    check(root==len(common)-1 and height[root]==6,"wrong adversary depth")
    check(set(range(len(proof["books"]),root))<=parents,"unreachable proof node")
    print("Certified",height[root],"failed trials on",paths[root],
          "adversary paths using",len(proof["nodes"]),"branch nodes")
    return sets


def verify(proof,witnesses):
    check(len(LIBRARY)==14896 and len(PRIVATE)==644,"action space")
    lower(witnesses,upper(proof))


if __name__=="__main__":
    verify(*read())
