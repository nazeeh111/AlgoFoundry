"""Recheck the network behind every table, all interventions and small trees."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from .evaluation import read,WEIGHTS,ACTORS,SEEDS
from .experiment import digest,write
from .graph import load,train,save
from .grid import Grid,from_faces
from .specialize import verified_table,load_table,choose
from .splits import GRID_FAMILIES
from .forest import layout
from .matrix import validate
from .bridge import encode
from verification.structures import verify_forest_corpus,independent,labels,small_trees
from verification.forest import require


def verify_weights(root):
    total=0
    scratch=Path("build/forest-replay.af")
    for s in SEEDS:
        folder=root/str(s)
        for var in ("feedback","shuffled"):
            data=json.loads((folder/var/"run.json").read_text())
            rows=[]
            prev=WEIGHTS/str(s)/"echo.af"
            for i,event in enumerate(data):
                dst=folder/var/(event["name"]+".af")
                params=load(prev)
                if i:
                    train(params,rows,s+54000+i,epochs=8,batch_size=len(rows),lr=.004,
                          beta=3,control=var)
                save(params,scratch)
                require(scratch.read_bytes()==dst.read_bytes(),"replayed update differs")
                if not event["safe"]:
                    rows.append(event["episode"])
                prev=dst
        for path in sorted(folder.rglob("*.proof.json")):
            actual=json.loads(path.read_text())
            base=path.name.split(".")[0]
            w=WEIGHTS/str(s)/(base+".af") if path.parent==folder else path.parent/(base+".af")
            expected=load_table(path.parent/(base+".table.json"))
            require(digest(w)==actual["weight_hash"],"wrong model digest")
            require(expected==verified_table(w),"network and certificate disagree")
            if not actual["safe"]:
                matrix,_=layout(actual["parents"])
                validate(matrix,actual["program"])
                validate(encode(matrix),actual["scalar"])
            total+=1
    return total


def enumerate_checks(root):
    scores=[]
    for p in root.rglob("*.proof.json"):
        r=json.loads(p.read_text())
        scores.append((load_table(p.with_name(p.name.replace(".proof.json",".table.json"))),
                       len(r["parents"]) if r["parents"] else 10**9))
    count=0
    # Test all labeled trees, excluding degrees above four. A vertex must
    # lose to a strictly higher priority in every claimed safe prefix size.
    for n in range(2,7):
        for adj in small_trees(n):
            best,forced=independent(adj)
            count+=1
            if min(forced)==best:
                continue
            sig=[s for _,s in labels(adj,[])]
            for t,fail_size in scores:
                if n<fail_size:
                    v=[t[k] for k in sig]
                    require(all(u==best or z<max(v) for u,z in zip(forced,v)),"smaller failure found")
    return count


def rescore(root):
    result={}
    for s in SEEDS:
        for branch in ("feedback","shuffled"):
            folder=root/str(s)/branch
            data=json.loads((folder/"run.json").read_text())
            scores=load_table(folder/(data[-1]["name"]+".table.json"))
            gaps=[]
            for f in GRID_FAMILIES:
                for r in read(Path("results/locked")/(f+".jsonl.gz")):
                    grid=Grid(frozenset((tuple(a),tuple(b)) for a,b in r["bonds"]),r["source"])
                    sel=choose(grid,scores,r["labels"])
                    p=from_faces(grid,sel,r["name"],r["labels"])
                    gaps.append(len(p["ops"])-r["optimum"])
            result[f"{s}-{branch}"]=gaps
    return result


def main(root):
    objects,n=verify_forest_corpus(root)
    print(objects,"table proofs",n,"independent matrix checks",flush=True)
    checked=verify_weights(root)
    print(checked,"verified model exports",flush=True)
    small=enumerate_checks(root)
    print(small,"labeled trees",flush=True)
    grids=rescore(root)
    write(root/"audit.json",dict(objects=objects,matrices=n,models=checked,small_trees=small,grid_gaps=grids))
    for label,gap in grids.items():
        print(label,sum(gap),gap.count(0),flush=True)


if __name__=="__main__":
    main(Path("results/forest"))
