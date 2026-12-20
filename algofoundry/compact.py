"""Build or verify an equal-curvature determinant product for an odd prime."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import numpy as np
from .scan import check
from .scan_search import save,read
from .period_search import build,random
from .period_policy import library,work_inputs,I
from .period_rl import decode,predict,engine,Q,ACTIONS
from .period_trial import rollout
from .periodic import peak_moments,verify_lifts,slopes

ROOT=Path(__file__).resolve().parents[1]
PANEL="83b8a3d27267896101ee94ffd0c7a6b1f7aa4976"


def check_design(record):
    p=record["p"]
    check(type(p) is int and 5<=p<=127,"prime outside replay scope")
    rows=slopes(p,record["intercepts"])
    powers=verify_lifts(rows,p,True)
    check(record["powers"]=={str(k):v for k,v in powers.items()},"product differs")
    info=peak_moments(p,powers)
    check(record["block"]==info,"order or moments")
    return info


def synthesize(p,tag,index,model=ROOT/"model/period.json",binary=ROOT/"build/period.so"):
    check(type(p) is int and 7<=p<=127 and 0<=index<6,"prime or start index")
    weights=read(model)
    check(weights["actions"]==list(ACTIONS),"wrong choices")
    distribution=predict(decode(weights["weights"]))[0]
    space=build(p)
    search=engine(library(binary),space)
    root=tag+f"/affine-{p}"
    states,ties=work_inputs(space,root+"/work",6,3*p)
    draws=random(root+"/draws").integers(Q,size=(6,3*p),dtype=I)
    selected=slice(index,index+1)
    report,_=rollout(search,distribution,states[selected],ties[selected],draws[selected])
    row=report["trials"][0]
    data=dict(p=p,seed=tag,start=index,initial=states[index].tolist(),
              model=sha256(model.read_bytes()).hexdigest(),success=row["success"],
              intercepts=row["final"],trace=row["path"],iterations=row["iterations"],
              proposals=row["iterations"]*(p-1)**2)
    if row["success"]:
        values=verify_lifts(slopes(p,row["final"]),p,True)
        data["powers"]={str(i):v for i,v in values.items()}
        data["block"]=peak_moments(p,values)
        check_design(data)
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prime",type=int,default=67)
    parser.add_argument("--start",type=int,default=0)
    parser.add_argument("--seed",default=PANEL)
    parser.add_argument("--verify",type=Path)
    parser.add_argument("--out",type=Path)
    opts=parser.parse_args()
    if opts.verify:
        print(json.dumps(check_design(read(opts.verify)),indent=2))
    else:
        result=synthesize(opts.prime,opts.seed,opts.start)
        if opts.out:
            save(opts.out,result)
        print(json.dumps({k:v for k,v in result.items() if k not in ("powers","initial","intercepts","trace")},
                         indent=2))
        if not result["success"]:
            raise SystemExit("No solution in the edit budget. Existence remains open for this run.")
