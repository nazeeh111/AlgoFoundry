"""Verify the shared-operation minimum independently of the vectorized search."""
from collections import defaultdict,Counter
from itertools import product
from pathlib import Path
import json
import runpy
import sys

base = runpy.run_path(str(Path(__file__).with_name("aggregate.py")))
check = base["check"]


def shared_count(low,high):
    # Fix anchor zero. A constant or identity unary map cannot distinguish
    # links on a fixed skeleton. With unary NOT the only branch codes are
    # the complements of the six associative, commutative binary tables.
    branch = [7,6,5,4,2,0]
    cases = []
    for f,n in enumerate(branch):
        for k,readout in enumerate(product((0,1),repeat=4)):
            for op in (1,2,3,4):
                if base["reduce_counts"](low[n],readout,op)==0 and \
                   base["reduce_counts"](high[n],readout,op)==1:
                    cases.append([0,f,2,*readout,op])
    return cases


def audit(root):
    source = base["read"](root/"sharing.json")
    data = source["panels"]
    total = 0
    for row in data:
        n = row["n"]
        tree = base["topology"](n,row["shape"])
        assignments = defaultdict(lambda:[[],[]])
        masks = {}
        for pattern in product((6,5),repeat=len(tree)):
            i = sum(1<<j for j,k in enumerate(pattern) if k==6)
            edges = [(a,b,k) for (a,b),k in zip(tree,pattern)]
            cost, label = base["matching"](n,edges)
            counts = base["branch_tallies"](n,edges)
            # Discard tables 001 and 011, impossible with a negating unary.
            z = 0
            for k in [0,2,4,5,6,7]:
                z = (z<<64)|base["bitmap"](counts[k])
            assignments[pattern.count(6),cost][label].append((i,z))
            if n==4 and row["shape"]=="chain" and i in (25,44):
                masks[i] = (counts,cost,label)
        found = []
        histogram = Counter()
        for (w,opt),(left,right) in assignments.items():
            for a,x in left:
                for b,y in right:
                    size = 2*(y&~x).bit_count()
                    histogram[str(size)] += 1
                    if size==2:
                        found.append([w,a,b,opt])
        check(row["histogram"]==dict(histogram) and sum(histogram.values())==row["pairs"] and
              len(found)==row["unique"] and min(found,default=None)==row["first"],"incorrect census")
        total += len(found)
        if masks:
            check(masks[25][1:]==(76,0) and masks[44][1:]==(76,1),"wrong teacher values")
            a,b = masks[25][0],masks[44][0]
            check(shared_count(a,b)==[[0,3,2,0,0,1,0,3]],"additional fit")
            check(2*sum((base["bitmap"](f)&~base["bitmap"](s)).bit_count()
                        for s,f in zip(a,b))==12,"wrong unrestricted count")
            check(source["witness"]==dict(masks=[25,44],forced=[0,12],optima=[76,76],full=12,
                    shared=[[0,3,2,0,0,1,0,3],[1,1,2,1,0,0,0,3]]),"witness record")
            # Independently enumerate all junction assignments, including terminals.
            for m,want in [(25,set()),(44,{2,3})]:
                def value(S):
                    return 54+len(S.intersection(range(4)))+sum(
                        (5+((m>>j)&1)-int(u in S)-int(v in S))//2 for j,(u,v) in enumerate(tree))
                scores = {frozenset(j for j in range(10) if t>>j&1):0 for t in range(1024)}
                raw = {k:value(k) for k in scores}
                check(max(raw.values())==76 and set.intersection(*[set(k) for k,v in raw.items()
                      if v==76])==want,"wrong forced junctions")
    check(len(data)==7 and total==2508 and
          [(r["n"],r["shape"]) for r in data]==[(1,"chain"),(2,"chain"),(3,"chain"),
          (4,"chain"),(4,"fork"),(5,"chain"),(5,"fork")],"family coverage")
    print("2,508 shared-operation identifying pairs. First at four junctions, masks 25 and 44.")


if __name__=="__main__":
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results"))
