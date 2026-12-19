"""Locked cross-family evaluation. No generator in this file feeds the learner."""
from __future__ import annotations
from itertools import product
from random import Random
from .matrix import Matrix
from .grid import Grid
from .coast import coast_grid

SPLIT_SEED = 20261219
GRID_FAMILIES = ("bonds","pores")
GENERAL = ("volume","projection","shell")
# These boxes are specified before inspection. Longitude and latitude are
# planar pixel coordinates here. None of the simulations is a weather model.
WINDOWS = {
    "baltic": (9,53,31,66),
    "japan": (129,30,146,44),
    "aegean": (21,35,30,41),
    "britain": (-11,49,3,59),
    "indonesia": (95,-11,126,6),
    "gulf": (-98,18,-80,31),
    "adriatic": (12,40,20,46),
    "norway": (3,57,22,71),
}


def grid_panel(family, count=64):
    if family not in (*GRID_FAMILIES,"shift"):
        raise ValueError(family)
    for i in range(count):
        seed = SPLIT_SEED*1000 + 100*(*GRID_FAMILIES, "shift").index(family) + i
        rng = Random(seed)
        w,h = rng.randint(9,12),rng.randint(9,12)
        if family=="shift":
            w,h = rng.randint(20,32),rng.randint(17,26)
            # Correlated voids and thin cracks, different from independent deletion.
            alive = set(product(range(w),range(h)))
            for _ in range(rng.randint(4,10)):
                a,b = rng.randrange(w),rng.randrange(h)
                x,y = rng.choice([(1,7),(7,1),(4,4),(5,3),(3,5)])
                alive.difference_update(product(range(a,a+x),range(b,b+y)))
            g = Grid.from_pixels(alive,i%2)
        elif family=="bonds":
            p = rng.uniform(.04,.22)
            full = Grid.from_pixels(product(range(w),range(h)),i%2)
            g = Grid(frozenset(b for b in sorted(full.bonds) if rng.random()>=p),i%2)
        else:
            p = rng.uniform(.05,.25)
            g = Grid.from_pixels((v for v in product(range(w),range(h)) if rng.random()>=p),i%2)
        yield f"{family}-{i:03}",g,seed+100000


def external_panel():
    for i,(name,box) in enumerate(WINDOWS.items()):
        yield name, coast_grid(box,28,20), SPLIT_SEED+i
    yield "world", coast_grid((-180,-90,180,90),180,90),SPLIT_SEED+900


def volume(rng, name):
    # Neighbor aggregation in a 3-D voxel subgraph. No spatial shifts.
    shape = [rng.randint(4,5) for _ in range(3)]
    p = rng.uniform(.04,.22)
    voxels = [v for v in product(*(range(n) for n in shape)) if rng.random()>=p]
    rng.shuffle(voxels)
    even = {v:j for j,v in enumerate(voxels) if sum(v)%2==0}
    rows = []
    for v in voxels:
        if sum(v)%2==0:
            continue
        row = [j for w,j in even.items() if sum(abs(a-b) for a,b in zip(v,w))==1]
        if row:
            rows.append(row)
    return Matrix.sets(name,rows)


def projection(rng, name):
    # Integrate pixels into detector strips at a bank of integer slopes.
    w,h = rng.randint(5,8),rng.randint(5,8)
    directions = rng.sample([(1,0),(0,1),(1,1),(1,-1),(2,1),(1,2),(2,-1),(-1,2)],4)
    outputs = {}
    permutation = rng.sample(range(w*h),w*h)
    for j,(a,b) in enumerate(directions):
        width = rng.choice([2,3])
        for x,y in product(range(w),range(h)):
            outputs.setdefault((j,(a*x+b*y)//width),[]).append(permutation[x+y*w])
    return Matrix.sets(name,outputs.values())


def shell(rng, name):
    # A pair of adjacent ellipsoidal bands in a cubic lattice. Offsets are
    # sites, not synthetic unit variables. All inequalities are integral.
    a,b,c = (rng.randint(2,6) for _ in range(3))
    cut = rng.randint(13,22)
    thick = rng.randint(6,13)
    rows = [[],[]]
    for x,y,z in product(range(-4,5),repeat=3):
        q = a*x*x+b*y*y+c*z*z
        if 0 < q <= cut+thick:
            rows[int(q>cut)].append((x,y,z))
    if not all(rows):
        return None
    return Matrix(name,1,2,tuple((i,0,*p) for i,row in enumerate(rows) for p in row))


def general_panel(family, count=40):
    generator = dict(volume=volume,projection=projection,shell=shell)[family]
    rng = Random(SPLIT_SEED+300+GENERAL.index(family))
    seen = set()
    for i in range(count):
        for _ in range(200):
            t = generator(rng, f"{family}-{i:03}")
            if t is not None and 32 < len(t.edges) <= 260 and t.canonical() not in seen:
                break
        else:
            raise ValueError("exhausted generator")
        seen.add(t.canonical())
        yield t
