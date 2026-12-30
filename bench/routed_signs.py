"""Synthesize depth-optimal comparisons for one replay update.

Each test compares two signed partial sums. Primitive orientations avoid
duplicating scaled or reversed tests. The optimizer works on many outputs
at once. One bit represents one desired classifier, not one input point.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from math import gcd
from pathlib import Path
from time import process_time
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import additive, conflict, require
from algofoundry.routed_replay import load
from bench.routed_train import pack

MODEL = Path("model/routed-signs.json")
RESULTS = Path("results/routed/signs.json")
BASE = 117
REJECT = 25


def primitive(row):
    divisor = gcd(*row)
    require(divisor, "zero direction")
    if next(v for v in row if v) < 0:
        divisor = -divisor
    return tuple(v//divisor for v in row)


def dot(row, point):
    return sum(a*b for a,b in zip(row,point,strict=True))


def vertex(left,right):
    a,b,c = left
    d,e,f = right
    return primitive((b*f-c*e,c*d-a*f,a*e-b*d))


def arrange():
    """Visit vertices, segment interiors and neighboring open cells exactly."""
    planes = sorted({primitive(row) for row in product(range(-2,3),repeat=3)
                     if min(row) < 0 < max(row)})
    edges = planes+[(1,0,0),(0,1,0),(0,0,1)]
    points = {p for a,b in combinations(edges,2) if min(p:=vertex(a,b)) >= 0}
    samples = {}

    def add(p):
        if min(p)>0:
            signs = tuple((v>0)-(v<0) for v in (dot(a,p) for a in planes))
            samples.setdefault(signs,primitive(p))

    for p in sorted(points):
        add(p)
    for a in edges:
        line = [p for p in points if not dot(a,p)]
        # Sort the intersection of this plane with the closed unit simplex.
        j = next(i for i in range(3) if len({Fraction(v[i],sum(v)) for v in line})>1)
        line.sort(key=lambda v: Fraction(v[j],sum(v)))
        for left,right in zip(line,line[1:]):
            middle = tuple(u+v for u,v in zip(left,right))
            add(middle)
            for side in (-1,1):
                # |a dot b| <= 12. Every nonzero dot at middle is an integer.
                add(tuple(13*u+side*v for u,v in zip(middle,a)))
    return planes,samples


def targets(model):
    """The raw input type, then successor states and their visible outputs."""
    tables = [tuple(range(REJECT+1))]
    index = {"column": (0,1)}
    for name in ("weights","advice","success"):
        m = model if name == "weights" else load(name)
        for label_only in (False,True):
            start = len(tables)
            for row in m.transitions:
                values = tuple(m.outputs[i] for i in row) if label_only else row
                tables.append((*values,None))
            index[name+("_display" if label_only else "_state")] = (start,len(tables))
    return tables,index


def compile_signs():
    start = process_time()
    m = load()
    planes, cells = arrange()
    classes = []
    for values in cells.values():
        book = additive([{v,-v} for v in values])
        classes.append(REJECT if conflict(book) else m.column(values))
    require(set(classes) == set(range(REJECT+1)), "incomplete classification")
    tables, index = targets(m)
    return optimize(planes,cells,classes,tables,index,started=start)


def optimize(planes, cells, classes, tables, index, *, started=None):
    """Return comparison depths, optionally compiling the original replay interface."""
    universe = (1 << len(classes))-1
    regions = [sum(1 << i for i,t in enumerate(classes) if t == k) for k in range(REJECT+1)]
    tests = [tuple(sum(1 << i for i,s in enumerate(cells) if s[j] == sign)
                   for sign in (-1,0,1)) for j in range(len(planes))]
    all_tasks = (1 << len(tables))-1
    equal = [[sum(1 << i for i,row in enumerate(tables) if row[j] == row[k])
              for j in range(REJECT+1)] for k in range(REJECT+1)]

    @lru_cache(None)
    def leaf(s):
        if not s:
            return all_tasks
        first = classes[(s & -s).bit_length()-1]
        same = all_tasks
        for j,points in enumerate(regions):
            if points & s:
                same &= equal[first][j]
                if not same:
                    break
        return same

    @lru_cache(None)
    def solvable(s,budget):
        known = leaf(s)
        if not budget or known == all_tasks:
            return known
        for left,middle,right in tests:
            x,y,z = left&s,middle&s,right&s
            if s in (x,y,z):
                continue
            if x.bit_count() < z.bit_count():
                x,z = z,x
            can = solvable(x,budget-1)
            if not can & ~known:
                continue
            can &= solvable(z,budget-1)
            if not can & ~known:
                continue
            known |= can & solvable(y,budget-1)
            if known == all_tasks:
                break
        return known

    def depths(s):
        scores = [None]*len(tables)
        for cost in range(len(planes)+1):
            done = solvable(s,cost)
            for i,old in enumerate(scores):
                if old is None and done & (1 << i):
                    scores[i] = cost
            if done == all_tasks:
                return {label:scores[a:b] for label,(a,b) in index.items()}
        raise ArithmeticError("missing comparison tree")

    all_depths = depths(universe)
    if started is None:
        solvable.cache_clear()
        leaf.cache_clear()
        return all_depths
    legal_depths = depths(universe ^ regions[REJECT])
    nodes = {}
    def tree(s, task, bound):
        if not s:
            return -1
        key = 1 << task
        if leaf(s) & key:
            label = tables[task][classes[(s & -s).bit_length()-1]]
            return -1 if label is None or (task == 0 and label == REJECT) else label
        while bound > 1 and solvable(s,bound-1) & key:
            bound -= 1
        require(bound >= 1, "nonconstant leaf")
        options = []
        for j,test in enumerate(tests):
            sides = tuple(v & s for v in test)
            if s not in sides and all(solvable(p,bound-1) & key for p in sides):
                options.append((max(p.bit_count() for p in sides), j, sides))
        _,j,children = min(options)
        item = (*planes[j], *(tree(v,task,bound-1) for v in children))
        return nodes.setdefault(item,BASE+len(nodes))

    column = tree(universe,0,all_depths["column"][0])
    roots = [tree(universe,index["weights_state"][0]+i,depth)
             for i,depth in enumerate(all_depths["weights_state"])]
    require(len(roots) == BASE, "wrong state count")
    report = dict(planes=planes, examples=list(cells.values()), classes=classes,
                  strict=all_depths, promised=legal_depths)
    graph = dict(column=column, roots=roots, nodes=list(nodes))
    print(len(cells),"patterns",len(planes),"tests",len(tables),"goals",len(nodes),"shared nodes")
    print("column",all_depths["column"],legal_depths["column"])
    print("operations",solvable.cache_info(),"process seconds",round(process_time()-started,4))
    solvable.cache_clear()
    leaf.cache_clear()
    return graph,report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not MODEL.exists() and not RESULTS.exists(),"existing artifacts")
    tree,results = compile_signs()
    for path,obj in ((MODEL,tree),(RESULTS,results)):
        data = pack(obj)
        if args.record:
            with path.open("xb") as stream:
                stream.write(data)
        require(path.read_bytes()==data,"different decision tree or depths")
        print(path,len(data),sha256(data).hexdigest())
    for key,depths in results["strict"].items():
        print(key,dict(sorted(Counter(depths).items())))
