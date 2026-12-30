"""New instrument families and a private comparison oracle for a finite experiment.

The caller supplies a registered seed, never observed by the policies.
Every nonempty subset can emit a separate private symbol. Only the
additional shared symbols and optional source of silence are stored.
"""
from hashlib import sha256
from itertools import product
from random import Random

from algofoundry.routed import require
from bench.routed_train import pack

FAMILIES = ("drop","exchange","triangle","bucket")
ORDERS = (5,6,7,8)
REPLICATES = 8


def roster():
    return list(product(FAMILIES,ORDERS,range(REPLICATES)))


def randomizer(seed,key,channel):
    data = pack(["quiet-panel-1",seed,key,channel])
    return Random(int.from_bytes(sha256(data).digest(),"big"))


def compatible(groups,silent):
    """Reject any two placements of A whose other labels could agree.

    Unequal causes of a shared symbol can be assigned at a new site on
    the two sides until the used sets agree. Identical causes can be left
    to the end. A site where both sides use A cannot witness a change.
    """
    letters = groups+([(0,silent)] if silent else [])
    pairs = {(x,y) for row in letters for x in row for y in row if x!=y and not x&y&1}
    frontier = [(0,0)]
    visited = set(frontier)
    for u,v in frontier:
        for x,y in pairs:
            if u&x or v&y:
                continue
            key = u|x,v|y
            if key[0]==key[1] and key[0]&1:
                return False
            if key not in visited:
                frontier.append(key)
                visited.add(key)
    return True


def generate(seed,key,*,nested=True):
    family,n,r = key
    rng = randomizer(seed,key,"symbols")
    bits = [1<<j for j in range(1,n)]
    silent = sum(rng.sample(bits,r%4))
    levels = [rng.randrange(1,18) for _ in range(n)]
    band = rng.randrange(2,8)
    def bucket(mask):
        return sum(levels[j] for j in range(n) if mask>>j & 1)//band
    def proposal():
        u,v,w,z = rng.sample(bits,4)
        if family=="drop":
            paths = ((1|u,u),(1|u|v,u),(1|u|v,u|v))
            return rng.choice((*paths,(1|u|v,u|v,u)) if nested else paths)
        if family=="exchange":
            return 1|u|rng.choice((0,v)),u|w|rng.choice((0,z))
        if family=="triangle":
            return rng.choice(((1|u,1|v,u|v),(1|u|v,u,v),
                               (1|u,1|v,u|v|w),(1|u|v,1|v|w,u|w)))
        require(family=="bucket","unknown family")
        level = bucket(1|u|rng.choice((0,v)))
        return tuple(m for m in range(1,1<<n) if m&u and m.bit_count()<=3 and bucket(m)==level)

    groups = []
    wanted = 1+(r//2+int(n%2)*2)%4
    for i in range(96):
        row = tuple(sorted(set(proposal())))
        if len({x&1 for x in row})!=2 or row in groups:
            continue
        if compatible(groups+[row],silent):
            groups.append(row)
            if len(groups)==wanted:
                break
    return dict(key=key,silent=silent,groups=groups,requested=wanted,proposals=i+1)


def directions(book):
    """Cover every disjoint winner and rival using at most four events together."""
    n = book["key"][1]
    def feature(s):
        return 1<<(2*s.bit_count()-1-s%2)
    by_cause = {s:{feature(s)} for s in range(1,1<<n) if s.bit_count()<=3}
    for row in book["groups"]:
        bits = 0
        for s in row:
            if s in by_cause:
                bits |= feature(s)
        for s in row:
            if s in by_cause:
                by_cause[s].add(bits)
    pairs = set()
    for x in by_cause:
        if not x&1:
            continue
        for y in by_cause:
            if not x&y and (x|y).bit_count()<=4:
                pairs.update(product(by_cause[x],by_cause[y]))
    return sorted({tuple(((x>>j)&1)-((y>>j)&1) for j in range(6)) for x,y in pairs})


def feedback_order(seed,key,rows):
    sequence = list(rows)
    randomizer(seed,key,"replies").shuffle(sequence)
    return sequence
