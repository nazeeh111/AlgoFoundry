"""Registered test generator. A pool description contains no oracle labels."""
from hashlib import sha256
from random import Random
from .cactus import as_matrix
from .compress import bridge, ring

FAMILIES = ("chain", "fork", "double")
REGIMES = ("structured", "random")


def random_stream(key, *tokens):
    tag="/".join(["selector-1",key,*map(str,tokens)])
    return Random(int.from_bytes(sha256(tag.encode()).digest(),"big"))


def shape(family, rng):
    links = []
    branches = []
    if family == "chain":
        n = rng.randint(11,13)
        links.extend((i-1,i) for i in range(1,n))
    else:
        centers = [0,0,0] if family == "fork" else [0,0,1,1]
        n = 1 if family == "fork" else 2
        if n==2:
            links.append((0,1))
        for root in centers:
            length = rng.randint(4,5) if family=="fork" else rng.randint(3,4)
            arm = list(range(n,n+length))
            n += length
            links.extend(zip([root]+arm,arm))
            branches.append(arm)
    return n, links, branches


def designate(family, branches, separate, rng):
    if family=="chain":
        a = 3 if separate else rng.choice((2,4))
        return set(range(1,1+a)) | set(range(a+3,9))
    if family=="fork":
        chosen = {0}
        take = [1,1,3] if separate else [1,2,2]
        rng.shuffle(take)
    else:
        chosen = {0,1}
        if separate:
            take = rng.choice(([1,1,2,2],[2,2,1,1]))
        else:
            take = rng.sample([1,2],2)+rng.sample([1,2],2)
    for arm,k in zip(branches,take):
        chosen.update(arm[:k])
    return chosen


def generate(key, family, regime, index):
    if family not in FAMILIES or regime not in REGIMES or not 0<=index<8:
        raise ValueError("unregistered pool")
    rng = random_stream(key, family, regime, index)
    n, internal, branches = shape(family,rng)
    degree = [0]*n
    for u,v in internal:
        degree[u] += 1
        degree[v] += 1
    terminal = [i for i,d in enumerate(degree) for _ in range(3-d)]
    links = internal+[(u,n+i) for i,u in enumerate(terminal)]
    needed = {"chain":6,"fork":6,"double":8}[family]
    evens = [rng.choice((6,8,10,12)) for _ in range(n-needed)]
    odds = [rng.choice((5,7,9,11)) for _ in range(len(links)-len(evens))]
    sizes = [rng.choice((19,21,23,25)) for _ in terminal]
    pool = []
    for i in range(4):
        a,b = evens.copy(),odds.copy()
        rng.shuffle(a)
        rng.shuffle(b)
        rng.shuffle(sizes)
        if regime=="structured":
            chosen = designate(family,branches,i==0,rng)
            even_slots = set()
            for u in range(n):
                if u not in chosen:
                    choices = [j for j,(v,w) in enumerate(links) if v==u and w>=n]
                    even_slots.add(rng.choice(choices))
            lengths = [a.pop() if j in even_slots else b.pop() for j in range(len(links))]
            if a or b or len(chosen)!=needed:
                raise ValueError("wrong prefix")
        else:
            lengths = a+b
            rng.shuffle(lengths)
        pool.append(dict(n=n, links=[[u,v,l] for (u,v),l in zip(links,lengths)],cycles=sizes.copy()))
    rng.shuffle(pool)
    return pool


def task(spec):
    children = [[] for _ in range(spec["n"]+len(spec["cycles"]))]
    for u,v,length in spec["links"]:
        children[u].append((v,length))
    def root(i):
        if i>=spec["n"]:
            return (ring(spec["cycles"][i-spec["n"]]),)
        return tuple(bridge(length,root(v)) for v,length in children[i])
    return as_matrix(root(0))[0]


def ordinary(key,index):
    if not 0<=index<128:
        raise ValueError("unknown tree")
    rng = random_stream(key, "plain", index)
    n = 32+index
    edges = []
    degree = [0]*n
    # Reserve one subdivision so the query always contains a two-port action.
    for i in range(1,n-1):
        p = rng.choice([j for j in range(i) if degree[j]<4])
        degree[p] += 1
        degree[i] += 1
        edges.append((i,p))
    u,v = edges.pop(rng.randrange(len(edges)))
    edges.extend([(u,n-1),(v,n-1)])
    graph = [set() for _ in range(n)]
    for u,v in edges:
        graph[u].add(v)
        graph[v].add(u)
    return graph
