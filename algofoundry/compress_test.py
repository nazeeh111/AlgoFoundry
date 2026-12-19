"""Evaluate the frozen small rankers against graph certificates and new matrices."""
from pathlib import Path
from itertools import product
import argparse
import gzip
import json
import hashlib

from .cactus import as_matrix
from .cactus_compiler import squares, emit
from .compress import HYPOTHESES,NAMES,bridge,ring,describe,score,write
from .specialize import load_table
from .matrix import validate
from .experiment import write as pretty
from verification.basis import comparisons, conflict, check
from verification.structures import independent, decode, check_deadlock


def load_heads(folder):
    freeze=json.loads((folder/"freeze.json").read_text())
    if freeze["names"]!=NAMES:
        raise ValueError("grammar changed")
    actors={"zero":{"obs":0,"w":[0]*4}}
    for key,digest in freeze["files"].items():
        raw=(folder/key).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("changed fits")
        if key=="source.json":
            continue
        data=json.loads(raw)
        for kind in ("exact","perceptron"):
            for tag in ("early","late"):
                if key!="joint.json" and tag=="early":
                    continue
                v=data[kind][tag]
                head={"obs":v["obs"],"w":v["w"]}
                name=kind+"-"+(Path(key).stem if tag=="late" else "trees")
                actors[name]=head
                if tag=="late" and key=="joint.json":
                    actors[name+"-no-bit"]={**head,"obs":0}
    return actors


def utility(head,s):
    marked=s.endswith("*")
    ds=list(map(int,s.rstrip("*")))
    return score(head,(len(ds),sum(ds),128*marked))


PAIRS=tuple(comparisons())


def margin(head):
    return min(utility(head,g)-utility(head,s) for g,s in PAIRS)


def failure(head,cases):
    guard,rival=min(PAIRS,key=lambda p:utility(head,p[0])-utility(head,p[1]))
    item=next(v for v in cases if (v["guard"],v["rival"])==(guard,rival))
    tiles,graph=conflict(item["rows"])
    root=tiles.index({(0,0),(1,0),(0,1),(1,1)})
    return graph,root


def closed():
    result={}
    for k in range(1,6):
        obj=json.loads(Path(f"results/observers/{k-1:02d}.json").read_text())
        check_deadlock(obj)
        result[k]=[decode(tree)[0] for _,tree in obj["core"]]
    return result


def counterexample(h,prior,cases,obstruction,cores):
    if h.get("obs",0)==7:
        if margin(h)>0:
            return {"universal":True,"margin":margin(h)}
        candidates=[failure(h,cases)]
    elif h.get("obs",0) in (0,6,8):
        candidates=[(obstruction,None)]
    else:
        candidates=[(g,0) for g in cores[h["obs"]]]
    for graph,root in candidates:
        ranks=priorities(graph,h,prior)
        if root is not None and ranks[root]!=max(ranks):
            continue
        best,forced=independent(graph)
        for v,x in enumerate(ranks):
            if (root is None or root==v) and x==max(ranks) and forced[v]<best:
                return dict(universal=False,graph=[sorted(row) for row in graph],
                            root=v,maximum=best,forced=forced[v],scores=ranks)
    raise ValueError(f"missing counterexample for {h}")


def priorities(graph,h,prior):
    if "rule" in h:
        if h["rule"]=="AF3":
            return [prior[tuple(sorted(len(graph[j]) for j in nb))] for nb in graph]
        tie=int(h["rule"]=="neighbor")
        return [-100*len(nb)+tie*sum(len(graph[j]) for j in nb) for nb in graph]
    return [score(h,t) for t in describe(graph)]


def mixed():
    for a,b,l in product(range(3,8),range(3,8),range(1,4)):
        first=list(ring(a))
        first[0]=(bridge(1),)
        first[1]=(bridge(l),)
        t,parts=as_matrix((tuple(first),ring(b)))
        yield (a,b,l),t


def select(graph,head,prior):
    indices=list(range(len(graph)))
    choices=[]
    while indices:
        rank=priorities(graph,head,prior)
        v=rank.index(max(rank))
        choices.append(indices[v])
        remaining=[j for j in range(len(graph)) if j!=v and j not in graph[v]]
        position={j:i for i,j in enumerate(remaining)}
        indices=[indices[i] for i in remaining]
        graph=[{position[j] for j in graph[i] if j in position} for i in remaining]
    return choices


def compare(actors,prior):
    totals={name:dict(exact=0,top_safe=0,cost=0) for name in actors}
    direct=optimum=0
    records=[]
    for name,t in mixed():
        tiles,graph=squares(t)
        if max(map(len,graph))!=4 or min(map(len,graph))!=1:
            raise ValueError("invalid target")
        best,forced=independent(graph)
        outputs={}
        direct+=t.direct
        optimum+=t.direct-best
        for key,head in actors.items():
            rank=priorities(graph,head,prior)
            safe=all(v==best for r,v in zip(rank,forced) if r==max(rank))
            chosen=select(graph,head,prior)
            program=emit(t,tiles,chosen)
            validate(t,program)
            cost=len(program["ops"])
            if cost<t.direct-best:
                raise ValueError("beaten optimum")
            totals[key]["exact"]+=int(cost==t.direct-best)
            totals[key]["top_safe"]+=int(safe)
            totals[key]["cost"]+=cost
            outputs[key]={"top_safe":safe,"selected":chosen,"program":program}
        records.append(dict(case=name,matrix=vars(t),best=t.direct-best,forced=forced,outputs=outputs))
    return dict(n=len(records),direct=direct,optimum=optimum,methods=totals),records


def run(src,out):
    out.mkdir(parents=True,exist_ok=True)
    actors=load_heads(src)
    actors.update({k:dict(rule=k) for k in ("degree","neighbor","AF3")})
    prior=load_table(Path("checkpoints/research/101/echo.table.json"))
    cases=json.loads(Path("results/basis/cases.json").read_text())
    check(cases)
    example=json.loads(Path("results/cycles/obstruction.json").read_text())
    obstruction=list(map(set,example["adjacency"]))
    cores=closed()
    certs={}
    for key,h in actors.items():
        certs[key]=counterexample(h,prior,cases,obstruction,cores)
    write(out/"certificates.json",certs)
    ambiguity=[]
    losses=json.loads((src/"joint.json").read_text())["losses"]
    for loss,(obs,w) in zip(losses,HYPOTHESES,strict=True):
        if loss==0:
            entry=dict(obs=obs,w=w)
            entry.update(counterexample(entry,prior,cases,obstruction,cores))
            ambiguity.append(entry)
    write(out/"ambiguity.json",ambiguity)
    result,records=compare(actors,prior)
    raw="".join(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n" for r in records).encode()
    file=out/"mixed.jsonl.gz"
    if file.exists():
        if gzip.decompress(file.read_bytes())!=raw:
            raise ValueError("different matrix results")
    else:
        with file.open("xb") as f:
            f.write(gzip.compress(raw,compresslevel=6,mtime=0))
    result["mixed_sha256"]=hashlib.sha256(raw).hexdigest()
    result["perfect"]=len(ambiguity)
    result["perfect_universal"]=sum(r["universal"] for r in ambiguity)
    print("universal among perfect",result["perfect_universal"],len(ambiguity))
    print("direct",result["direct"],"optimum",result["optimum"])
    for name,stats in result["methods"].items():
        stats.update(actors[name])
        stats["universal"]=certs[name]["universal"]
        if stats["universal"] and (stats["exact"]!=result["n"] or stats["top_safe"]!=result["n"]):
            raise ValueError("certificate broken")
        print(name,stats["universal"],stats["exact"],stats["top_safe"],stats["cost"],flush=True)
    pretty(out/"summary.json",result)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/compression"))
    p.add_argument("--out",type=Path,default=Path("build/composition"))
    args=p.parse_args()
    run(args.src,args.out)
