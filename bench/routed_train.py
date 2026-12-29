"""Learn a local scoring program from small signed arithmetic experiments.

The learner has no classifier for the general codebook problem. It routes
three events to three sites, collects actual measurement triples and
rejects any source task on which identical observations disagree. Ranks
are fitted by integer weight changes on unsuccessful comparisons.
"""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
from time import process_time_ns
import json
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.routed import SUBSETS,features,require,signatures

PARAMETERS=Path("model/routed.json")
LOG=Path("results/routed/training.zlib")
LIMIT=256


def pack(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def trial(values):
    """Get every legal small observation, with one witness kept for each comparison."""
    book=[set() for _ in range(8)]
    observations={}
    collision=None
    for sites in product(range(3),repeat=3):
        groups=[sum(1<<i for i,k in enumerate(sites) if k==j) for j in range(3)]
        for signs in product((-1,1),repeat=3):
            signals=[0,0,0]
            for j,c,v in zip(sites,signs,values,strict=True):
                signals[j]+=c*v
            for i,x in zip(groups,signals,strict=True):
                book[i].add(x)
            point=tuple(signals)
            previous=observations.setdefault(point,(sites,signs))
            if previous[0][0]!=sites[0] and collision is None:
                collision=[point,previous,(sites,signs)]
    if collision is not None:
        return dict(values=values,collision=collision)
    masks=signatures(book)
    evidence={}
    for point,(sites,signs) in observations.items():
        target=sites[0]
        for j,x in enumerate(point):
            if j!=target:
                edge=masks[point[target]],masks[x]
                evidence.setdefault(edge,[sites,signs,j,point])
    return dict(values=values,edges=[[x,y,*evidence[x,y]] for x,y in sorted(evidence)])


def source():
    return [[trial(values) for values in product(range(1,m+1),repeat=3)
             if max(values)==m or m==2] for m in (2,3,4)]


def pool(tasks):
    return sorted({(x,y) for t in tasks for x,y,*_ in t.get("edges",())})


def obstruction(mask,edges):
    """A directed cycle rules out every strict score on this representation."""
    graph=defaultdict(set)
    for x,y in edges:
        graph[x&mask].add(y&mask)
    done=set()
    def walk(i,path):
        if i in path:
            return path[path.index(i):]+[i]
        if i not in done:
            for j in sorted(graph.get(i,())):
                result=walk(j,path+[i])
                if result:
                    return result
            done.add(i)
        return []
    for start in sorted(graph):
        cycle=walk(start,[])
        if cycle:
            return cycle
    return []


def fit(mask,edges,initial):
    """Unnormalized perceptron. Resolve equal margins by the difference vector."""
    w=tuple(v if mask>>k&1 else 0 for k,v in enumerate(initial))
    constraints={}
    for x,y in edges:
        d=tuple(a-b for a,b in zip(features(x&mask),features(y&mask),strict=True))
        constraints.setdefault(d,(x,y))
    require(bool(constraints),"no source comparisons")
    history=[]
    for step in range(LIMIT+1):
        score,d=min((sum(a*b for a,b in zip(w,v,strict=True)),v) for v in constraints)
        if score>0:
            return dict(mask=mask,subsets=list(SUBSETS),weights=list(w)),history
        if step==LIMIT:
            break
        w=tuple(a+b for a,b in zip(w,d,strict=True))
        history.append([score,*constraints[d],w])
    return None,history


def discover(edges,initial,allowed=None):
    history=[]
    candidates=range(256) if allowed is None else allowed
    for mask in sorted(candidates,key=lambda m:(m.bit_count(),m)):
        cycle=obstruction(mask,edges)
        if cycle:
            history.append([mask,"cycle",cycle])
            continue
        proposal,updates=fit(mask,edges,initial)
        history.append([mask,"accepted" if proposal else "capped",updates])
        if proposal:
            return proposal,history
    raise ValueError("program budget exhausted")


def train():
    blocks=source()
    episodes=[pool(b) for b in blocks]
    zeros=[0]*8
    policies={"initial":dict(mask=0,subsets=list(SUBSETS),weights=zeros)}
    search={}
    def fit_one(name,groups,w=zeros,masks=None):
        E=sorted({edge for g in groups for edge in episodes[g]})
        p,log=discover(E,w,masks)
        search[name]=dict(groups=groups,initial=w,rounds=log)
        policies[name]=p
        return p["weights"]

    prior=zeros
    for j,label in enumerate(("two","three","final")):
        prior=fit_one(label,list(range(j+1)),prior)
        fit_one(label+"_alone",[j])
    fit_one("pooled",[0,1,2])
    fit_one("no_replay",[2],policies["three"]["weights"])
    fit_one("early_last",[0,2])
    fit_one("middle_last",[1,2])
    fit_one("dense",[0,1,2],zeros,[255])
    # Hold the final representation constant. Only the warm weights carry over.
    mask=policies["final"]["mask"]
    w=zeros
    for j in range(3):
        w=fit_one("fixed_"+str(j+1),[j],w,[mask])
    return policies["final"],dict(blocks=blocks,policies=policies,search=search,limit=LIMIT)


def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("--record",action="store_true")
    args=arg.parse_args()
    start=process_time_ns()
    model,archive=train()
    elapsed=process_time_ns()-start
    weights,data=pack(model),pack(archive)
    if args.record:
        require(not PARAMETERS.exists() and not LOG.exists(),"existing fit")
        with PARAMETERS.open("xb") as f:
            f.write(weights)
        with LOG.open("xb") as f:
            f.write(zlib.compress(data,9))
    require(weights==PARAMETERS.read_bytes() and zlib.decompress(LOG.read_bytes())==data,"changed training")
    for name,s in archive["search"].items():
        policy=archive["policies"][name]
        print(name,policy["mask"],policy["weights"],"hypotheses",len(s["rounds"]),
              "updates",sum(len(r[2]) for r in s["rounds"] if r[1]!="cycle"))
    print("model",len(weights),sha256(weights).hexdigest())
    print("uncompressed log",len(data),sha256(data).hexdigest(),"training CPU ns",elapsed)


if __name__=="__main__":
    main()
