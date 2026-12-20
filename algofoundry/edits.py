"""Execute charge-counting tree programs and certify them by finite closure.

The decoded program sees a rooted forest. Every enabled edge is passed to
the child reduction. Banning a sharing opportunity makes the child a root.
The requested row sums themselves never change.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import json
import math

from .selector import OPERATIONS,UNARIES

WIDTHS=(6,4,2,2)
CODES=tuple(product(*(range(k) for k in WIDTHS)))
WEIGHTS=Path(__file__).resolve().parents[1]/"model"/"edits.json"


def decode(rows):
    if tuple(map(len,rows))!=WIDTHS or any(type(v) not in (int,float) or not math.isfinite(v)
                                            for row in rows for v in row):
        raise ValueError("expected 14 finite parameters")
    return tuple(max(range(len(row)),key=row.__getitem__) for row in rows)


def load(path=WEIGHTS):
    record=json.loads(Path(path).read_bytes())
    code=decode(record["logits"])
    if record["architecture"]!="AF-edits-1" or list(code)!=record["code"]:
        raise ValueError("inconsistent checkpoint")
    return code


def check_parent(parent):
    """Parent indices precede their children. Roots have index -1."""
    if not parent or any(type(v) is not int or v < -1 or v>=u for u,v in enumerate(parent)):
        raise ValueError("expected a nonempty topologically numbered forest")


def identity(op):
    return next((i for i in (0,1) if op[i]==0 and op[i+1]==1),0)


def states(parent,code,disabled=()):
    check_parent(parent)
    if tuple(code) not in CODES:
        raise ValueError("invalid program")
    cut=set(disabled)
    if any(type(v) is not int or not 0<=v<len(parent) or parent[v]<0 for v in cut):
        raise ValueError("invalid disabled child ID")
    fold,unary=OPERATIONS[code[0]],UNARIES[code[1]]
    empty=identity(fold)
    z=[None]*len(parent)
    for u in range(len(parent)-1,-1,-1):
        v=parent[u]
        z[u]=unary[empty if z[u] is None else z[u]]
        if v>=0 and u not in cut:
            z[v]=z[u] if z[v] is None else fold[z[v]+z[u]]
    return z


def count(parent,code,disabled=()):
    return sum(code[2+b] for b in states(parent,code,disabled))


def parse(shape):
    stack=[]
    parent=[]
    for x in shape:
        if x=="(":
            parent.append(stack[-1] if stack else -1)
            stack.append(len(parent)-1)
        elif x==")" and stack:
            stack.pop()
        else:
            raise ValueError("invalid rooted tree")
    if stack or parent.count(-1)!=1:
        raise ValueError("expected one tree")
    return parent


def key(shape):
    return len(shape),shape


@lru_cache(maxsize=None)
def shapes(n):
    """Unordered rooted trees as sorted lists of child encodings."""
    if n==1:
        return ("()",)
    if not 1<n<=12:
        raise ValueError("small enumerator")
    def build(left,smallest):
        if not left:
            yield ()
        for size in range(smallest,left+1):
            for child in shapes(size):
                for rest in build(left-size,size):
                    if not rest or len(child)!=len(rest[0]) or child<=rest[0]:
                        yield (child,)+rest
    return tuple(sorted("("+"".join(sorted(xs))+")" for xs in build(n-1,1)))


def brute(parent):
    """Exhaustive labeler for small trees. No message recurrence."""
    edges=[(1<<a)|(1<<b) for a,b in enumerate(parent) if b>=0]
    if len(edges)>15:
        raise ValueError("exhaustive oracle is only for small teaching problems")
    def solve(i,taken):
        if i==len(edges):
            return 0
        best=solve(i+1,taken)
        if not taken&edges[i]:
            best=max(best,1+solve(i+1,taken|edges[i]))
        return best
    return solve(0,0)


@lru_cache(maxsize=96)
def certify(code):
    """Compare a learned state with a free-vertex bit on all finite trees.

    Each reachable pair keeps a shortest concrete witness. The auxiliary
    closure is the set of possible nonempty child folds at an unbounded
    degree node. Empty and singleton folds have distinct conventions.
    """
    op=OPERATIONS[code[0]]
    unary=UNARIES[code[1]]
    reach={(1,unary[identity(op)]):"()"}
    groups={}
    while True:
        before=reach.copy(),groups.copy()
        for x,w in tuple(reach.items()):
            if x not in groups or key(w)<key(groups[x]):
                groups[x]=w
            for (a,b),y in tuple(groups.items()):
                pair=(int(a or x[0]),op[b+x[1]])
                z=y+w
                if pair not in groups or key(z)<key(groups[pair]):
                    groups[pair]=z
        for (a,b),piece in groups.items():
            pair=(1-a,unary[b])
            z="("+piece+")"
            if pair not in reach or key(z)<key(reach[pair]):
                reach[pair]=z
        if before==(reach,groups):
            break
    bad=[w for (q,b),w in reach.items() if code[2+b]!=1-q]
    witness=min(bad,key=key) if bad else None
    if witness:
        parent=parse(witness)
        if count(parent,code)==brute(parent):
            raise ValueError("failed to construct a counterexample")
    return dict(exact=not bad,counterexample=witness,
                states=sorted([a,b,w] for (a,b),w in reach.items()),
                folds=sorted([a,b,w] for (a,b),w in groups.items()))
