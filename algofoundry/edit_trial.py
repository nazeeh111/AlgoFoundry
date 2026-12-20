"""Post-freeze evaluation. No part of charge fitting imports this file."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse
import gzip
import json
from .compress import write
from .edits import CODES,states,load
from .edit_inputs import challenge

SEED="8648bb4804098517771f9643c18083a27ce68a1f"


def independent(parent,changes):
    """Leaf matching after cuts, ignoring every hidden bit."""
    cut=set(changes)
    used=set()
    for y in range(len(parent)-1,-1,-1):
        x=parent[y]
        if x>=0 and y not in cut and x not in used and y not in used:
            used.update([x,y])
    return len(used)//2


def predictions(parent,changes):
    """The count heads of four programs share the same state computation."""
    costs=[]
    for c in CODES[::4]:
        ones=sum(states(parent,c,changes))
        costs.extend([0,ones,len(parent)-ones,len(parent)])
    return costs


def save(path,data):
    raw=(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
    if not path.exists():
        with path.open("xb") as f:
            f.write(gzip.compress(raw,compresslevel=7,mtime=0))
    if gzip.decompress(path.read_bytes())!=raw:
        raise ValueError("changed predictions")
    return sha256(raw).hexdigest()


def evaluate(out,timing):
    onset=process_time(),perf_counter()
    selected=load()
    idx=CODES.index(selected)
    records=[]
    errors=defaultdict(lambda:[[] for _ in CODES])
    out.mkdir(parents=True,exist_ok=True)
    for tag,j,p,cases in challenge(SEED):
        rows=[]
        family=tag.split("-")[0]
        for changes in cases:
            prediction=predictions(p,changes)
            truth=independent(p,changes)
            rows.append(dict(cuts=changes,answer=truth,predictions=prediction))
            for group in (family,"all"):
                for vals,est in zip(errors[group],prediction,strict=True):
                    vals.append(abs(est-truth))
        if j:
            if [r["answer"] for r in records[-1]["rows"]]!=[r["answer"] for r in rows]:
                raise ValueError("answer changes with orientation")
        records.append(dict(tag=tag,orientation=j,parent=p,rows=rows))
        if tag.endswith("-4096-2") and j==2:
            print(family,len(records),"orientations processed",flush=True)
    digest=save(out/"predictions.json.gz",records)
    report={k:[dict(total=len(v),exact=v.count(0),absolute=sum(v),worst=max(v)) for v in g]
            for k,g in errors.items()}
    codes=[i for i,x in enumerate(report["all"]) if x["worst"]==0]
    print("perfect codes in test",codes,"released",idx,report["all"][idx],flush=True)
    summary=dict(seed=SEED,sha256=digest,index=idx,perfect=codes,methods=report)
    write(out/"accuracy.json",summary)
    if timing:
        write(timing,dict(cpu=process_time()-onset[0],elapsed=perf_counter()-onset[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/edit-test"))
    p.add_argument("--timings",type=Path)
    args=p.parse_args()
    evaluate(args.out,args.timings)
