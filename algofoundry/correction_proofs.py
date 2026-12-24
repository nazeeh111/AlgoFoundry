"""Reissue an exact minimum-precision certificate for every training input."""
import argparse
from pathlib import Path
from time import process_time,perf_counter

from .prediction import dot, inverse, Prediction
from .response_solver import Face, minimize, threshold, real
from .round_space import Request, exchange
from .scan_search import read,save
from .train_correction import stage,split
from .two_attempts import require


def polynomial(spec):
    # The known consecutive run has determinant one in the difference
    # chart on its complement. Start there, independently of the support
    # found by the old real exchange routine.
    offset = spec.lag if spec.family=="missing" else 0
    ids = tuple(i for i in range(spec.n+1) if not offset<=i<=offset+spec.k)
    h = list(zip(*spec.columns))
    transform = inverse([h[i] for i in ids])
    directions = tuple(tuple(dot(row,q) for q in zip(*transform)) for row in h)
    face = Face(ids,tuple(range(spec.size)),1,directions,transform)
    root = minimize(spec.base,spec.weights,face)
    opt = exchange(spec)
    require(root.norm==opt.real*root.face.D,"independent optima disagree")
    return opt,root


def solve(item,cap=20000):
    info = item["spec"]
    if stage(info["family"])<3:
        opt,root = polynomial(Request.parse(info))
    else:
        opt,root = real(Prediction.parse(info))
    answer = threshold(opt,root,max_subproblems=cap)
    require(answer["status"]=="success",(item["key"],answer["status"],answer["work"]))
    proof = answer["proof"]
    require(proof["bits"]==item["bits"],(item["key"],proof["bits"],item["bits"]))
    return dict(key=item["key"],proof=proof,initial=root.pivots,
                history=answer["history"],work=answer["work"])


def run(inputs,out,timing=None):
    records = read(inputs)
    split(records)
    results = []
    out.mkdir(parents=True,exist_ok=False)
    start = process_time(),perf_counter()
    for j,item in enumerate(records,1):
        record = solve(item)
        results.append(record)
        if j%50==0 or j==len(records):
            print(j,item["key"],sum(r["work"]["continuous"] for r in results),flush=True)
    save(out/"references.json",results)
    if timing:
        save(timing,dict(cpu=process_time()-start[0],wall=perf_counter()-start[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timing",type=Path)
    run(**vars(p.parse_args()))
