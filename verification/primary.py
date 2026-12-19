"""Reconstruct the main score without importing the learner or native solver.

Run from the repository root with python3 -I verification/primary.py.
"""
import argparse
from collections import defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import combinations
import json
from pathlib import Path
from random import Random


def require(ok,message):
    if not ok:
        raise ValueError(message)


def rows(folder,name):
    raw=gzip.decompress((folder/(name+".jsonl.gz")).read_bytes())
    ref=(folder/(name+".jsonl.sha256")).read_text().split()
    require(ref==[hashlib.sha256(raw).hexdigest(),
                  hashlib.sha256((folder/"manifest.json").read_bytes()).hexdigest()],
            "receipt mismatch")
    return [json.loads(line) for line in raw.splitlines()]


def recover(record):
    # Reconstruct squares from two-source intersections of output neighborhoods.
    bonds=[(tuple(p),tuple(q)) for p,q in record["bonds"]]
    vertices={v for edge in bonds for v in edge}
    src=sorted(p for p in vertices if sum(p)%2==record["source"])
    Random(record["labels"]).shuffle(src)
    ids={p:k for k,p in enumerate(src)}
    dest=defaultdict(set)
    for p,q in bonds:
        if p in ids:
            p,q=q,p
        require(q in ids and p not in ids and q not in dest[p],"invalid half-sweep")
        dest[p].add(q)
    occurrences=defaultdict(list)
    for out,terms in dest.items():
        for pair in combinations(sorted(terms),2):
            occurrences[pair].append(out)
    keys={}
    edges=defaultdict(list)
    for pair,targets in occurrences.items():
        if len(targets)==1:
            continue
        require(len(targets)==2,"extra reuse")
        pts=tuple(targets)+pair
        v=min(pts)
        require(v not in keys,"duplicate square")
        keys[v]=tuple(sorted(ids[i] for i in pair))
        for a in pair:
            for b in targets:
                edges[a,b].append(v)
    adj={v:set() for v in keys}
    for sharing in edges.values():
        for i,j in combinations(sharing,2):
            adj[i].add(j)
            adj[j].add(i)
    require(len(keys)==record["faces"] and len(bonds)-len(dest)==record["direct"],"input counts")
    return keys,adj


def verify(record,keys,adj):
    proof=record["certificate"]
    matched=set()
    for a,b in proof["matching"]:
        i,j=tuple(a),tuple(b)
        require(j in adj[i] and not {i,j}&matched,"nonmatching")
        matched.update((i,j))
    cover=set(map(tuple,proof["cover"]))
    require(cover<=keys.keys() and len(matched)==2*len(cover),"cover size")
    chosen=set(keys)-cover
    require(chosen==set(map(tuple,proof["selected"])) and
            all(not (adj[v]&chosen) for v in chosen),"invalid cover")
    require(record["optimum"]==record["direct"]-len(chosen),"incorrect optimum")
    return len(chosen)


def check(folder):
    report=json.loads((folder/"summary.json").read_text())["primary"]
    methods=report["methods"]
    tables={}
    for tag in methods:
        if tag in ("frequency","min_degree","neighbor"):
            continue
        for seed in (101,211,307,401,503):
            root=Path("checkpoints/research")/str(seed)
            t=root/(tag+".table.json")
            ref=json.loads((root/"run.json").read_bytes())["checkpoints"][tag]
            require(hashlib.sha256(t.read_bytes()).hexdigest()==ref["table_sha256"],"bad table")
            tables[f"{seed}-{tag}"]={tuple(s):q for s,q in json.loads(t.read_bytes())}
    result=defaultdict(list)
    exact=defaultdict(int)
    costs=defaultdict(int)
    direct=optimum=number=replayed=0
    for family in ("bonds","pores"):
        data=rows(folder,family)
        require(len(data)==64,"bad family length")
        for record in data:
            keys,adj=recover(record)
            saving=verify(record,keys,adj)
            best=record["optimum"]
            optimum+=best
            direct+=record["direct"]
            number+=1
            require(set(record["selections"])==set(tables)|{"frequency","neighbor","min_degree"},"method list")
            for name,moves in record["selections"].items():
                live=set(keys)
                for move in moves:
                    v=tuple(move)
                    require(v in live,"competing selections")
                    if name in ("101-dense","101-echo","101-start"):
                        # Recompute every candidate from scratch. No queue or cached degrees.
                        def rank(u):
                            s=tuple(sorted(len(adj[w]&live) for w in adj[u]&live))
                            return -tables[name][s],keys[u]
                        require(v==min(live,key=rank),"ranking disagrees")
                        replayed+=1
                    live.difference_update(adj[v])
                    live.remove(v)
                require(not live and len(moves)<=saving,"incomplete or impossible plan")
                gap=saving-len(moves)
                costs[name]+=best+gap
                exact[name]+=int(gap==0)
                result[name].append(Fraction(gap,max(1,saving)))
    require((number,direct,optimum)==(report["n"],report["direct"],report["optimum"]),"wrong totals")
    for tag,method in methods.items():
        keys=[tag] if tag in result else [f"{s}-{tag}" for s in (101,211,307,401,503)]
        key=keys[0]
        require((costs[key],exact[key])==(method["release_total"],method["release_exact"]),"release mismatch")
        regret=float(sum(sum(result[k]) for k in keys)/(number*len(keys)))
        require(abs(regret-method["regret"])<1e-12,"regret mismatch")
    return dict(tasks=number,direct=direct,optimum=optimum,policies=len(result),
                selections_checked=number*len(result),decisions_recomputed=replayed,
                final=costs["101-echo"],early=costs["101-dense"],exact_final=exact["101-echo"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path,nargs="?",default=Path("results/locked"))
    print(json.dumps(check(p.parse_args().folder),sort_keys=True))
