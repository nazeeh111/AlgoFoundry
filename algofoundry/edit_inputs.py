"""Registered generation of unseen forests. No solution procedure lives here."""
from hashlib import sha256
from heapq import heapify,heappop,heappush
from random import Random

FAMILIES=("path","binary","comb","broom","cayley","recursive")
SIZES=(31,63,127,256,511,1024,2049,4096)
SCALE=(256,4096,65536)


def generator(seed,context):
    if len(seed)!=40 or any(v not in "0123456789abcdef" for v in seed):
        raise ValueError("40 hexadecimal digits expected")
    return Random(int(sha256(f"{seed}/{context}".encode()).hexdigest(),16))


def tree(name,n,rng):
    if n<3 or name not in FAMILIES:
        raise ValueError("bad family or size")
    if name=="path":
        return [(i-1,i) for i in range(1,n)]
    if name=="binary":
        return [((i-1)//2,i) for i in range(1,n)]
    if name in ("comb","broom"):
        m=(n+1)//2
        return [(i-1,i) for i in range(1,m)]+[(i-m if name=="comb" else m-1,i) for i in range(m,n)]
    if name=="recursive":
        return [(rng.randrange(i),i) for i in range(1,n)]
    # Uniform labeled tree via a uniformly sampled Prüfer sequence.
    code=rng.choices(range(n),k=n-2)
    deg=[1]*n
    for v in code:
        deg[v]+=1
    leaves=[u for u,v in enumerate(deg) if v==1]
    heapify(leaves)
    sides=[]
    for v in code:
        sides.append((heappop(leaves),v))
        deg[v]-=1
        if deg[v]==1:
            heappush(leaves,v)
    return sides+[tuple(leaves)]


def orient(edges,root,reverse=False):
    """BFS numbering, with edge index to child index for the same physical edits."""
    n=len(edges)+1
    succ=[[] for _ in range(n)]
    for i,(u,v) in enumerate(edges):
        succ[u].append((v,i))
        succ[v].append((u,i))
    order=[root]
    pos={root:0}
    parent=[-1]
    children=[None]*len(edges)
    for u in order:
        for v,i in sorted(succ[u],reverse=reverse):
            if v in pos:
                continue
            parent.append(pos[u])
            children[i]=pos[v]=len(order)
            order.append(v)
    if len(parent)!=n or any(v is None for v in children):
        raise ValueError("expected a tree")
    return parent,children


def challenge(seed):
    for name in FAMILIES:
        for n in SIZES:
            for repeat in range(3):
                tag=f"{name}-{n}-{repeat}"
                rng=generator(seed,"prediction/"+tag)
                edges=tree(name,n,rng)
                roots=[0,n-1,rng.randrange(1,n-1)]
                masks=[rng.sample(range(n-1),k) for k in sorted({0,1,2,8,min(32,n-1),n//2,n-1})]
                for j,root in enumerate(roots):
                    p,ids=orient(edges,root,j==1)
                    cases=[[ids[i] for i in row] for row in masks]
                    yield tag,j,p,cases


def benchmark(seed):
    for name in FAMILIES:
        for n in SCALE:
            tag=f"{name}-{n}"
            rng=generator(seed,"speed/"+tag)
            p,_=orient(tree(name,n,rng),0)
            rows=[]
            for k in sorted({1,2,8,32,n//4}):
                # A batch is independent of all earlier batches.
                q=64 if k<=32 else 8
                rows.append((k,[rng.sample(range(1,n),k) for _ in range(q)]))
            yield tag,p,rows
