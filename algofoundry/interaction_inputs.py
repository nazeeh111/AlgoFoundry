"""Fresh random inputs. Only the experiment seed enters from outside."""
from pathlib import Path
import runpy

base=runpy.run_path(str(Path(__file__).with_name("edit_inputs.py")))
generator,tree,orient=(base[k] for k in ("generator","tree","orient"))
FAMILIES=base["FAMILIES"]+("star","brush","islands")
SIZES=(128,1024,8192,65536,262144)


def sample(seed,kind,n):
    rng=generator(seed,"glue-v1/"+kind+"/"+str(n))
    if kind=="star":
        edges=[(0,i) for i in range(1,n)]
    elif kind=="brush":
        # Half the vertices form a spine. The remainder are bristles of
        # length one to five, attached at independent uniform locations.
        m=n//2
        edges=[(i-1,i) for i in range(1,m)]
        next_id=m
        while next_id<n:
            v=rng.randrange(m)
            for _ in range(min(n-next_id,rng.randrange(1,6))):
                edges.append((v,next_id))
                v=next_id
                next_id+=1
    else:
        edges=tree("cayley" if kind=="islands" else kind,n,rng)
    permutation=list(range(n))
    rng.shuffle(permutation)
    edges=[(permutation[u],permutation[v]) for u,v in edges]
    rng.shuffle(edges)
    return rng,edges


def stress(seed):
    for n in (31,127):
        for kind in FAMILIES:
            rng,edges=sample(seed,kind,n)
            drops=set(rng.sample(range(n-1),n//9)) if kind=="islands" else set()
            usable=[i for i in range(n-1) if i not in drops]
            marks=[rng.sample(usable,k) for k in (0,1,2,3,5,len(usable)//2,len(usable))]
            roots=[0,n-1,rng.randrange(1,n-1)]
            for j,u in enumerate(roots):
                parent,ids=orient(edges,u,j==1)
                for i in drops:
                    parent[ids[i]]=-1
                yield f"{kind}-{n}",j,parent,[[ids[i] for i in batch] for batch in marks]


def timing(seed):
    for n in SIZES:
        for kind in FAMILIES:
            rng,edges=sample(seed,kind,n)
            parent,ids=orient(edges,rng.randrange(n))
            if kind=="islands":
                for i in rng.sample(range(n-1),n//9):
                    parent[ids[i]]=-1
            w=[rng.randint(-97,97) if u>=0 else 0 for u in parent]
            yield f"{kind}-{n}",parent,w,rng.getrandbits(32)
