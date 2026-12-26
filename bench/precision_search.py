"""Archived design cases without supplying their bit depths to the actors."""
from argparse import ArgumentParser
from pathlib import Path

from algofoundry.precision_search import prepare_problem, search
from algofoundry.response_solver import threshold
from algofoundry.scan_search import read, save
from algofoundry.train_correction import clock, duration, split
from algofoundry.two_attempts import require, Policy, START
from verification.correction import shifted,polynomial


def compare(spec,weights,rotation,shared=False):
    tick = clock()
    opt,root = prepare_problem(spec)
    times = {"geometry":duration(tick)}
    records = {}
    actors = [("ascending",None),("volume",None),("initial",START),("learned",weights)]
    for key,actor in actors[rotation:]+actors[:rotation]:
        mark = clock()
        if key=="ascending":
            r = threshold(opt,root,max_subproblems=20000)
        else:
            r = search(opt,root,actor,share=shared)
        times[key] = duration(mark)
        proof = r.pop("proof")
        require(proof is not None,(key,r["status"]))
        verifier = shifted if spec["family"] in ("cycle","surface") else polynomial
        nodes = verifier["verify"](proof)
        r.update(nodes_below=nodes,depth=proof["bits"],x=proof["x"])
        records[key] = r
    require(len({r["depth"] for r in records.values()})==1,"different answers")
    return records,times


def run(inputs,model,out,cost,shared=False):
    samples = read(inputs)
    split(samples)
    w = Policy.load(read(model))
    reports,times = [],[]
    for j,item in enumerate(samples):
        r,t = compare(item["spec"],w,j%4,shared)
        require(r["ascending"]["depth"]==item["bits"], "wrong historical depth")
        reports.append(dict(key=item["key"],results=r))
        times.append(dict(key=item["key"],values=t))
        if (j+1)%50==0 or j+1==len(samples):
            print(j+1, item["key"],sum(r["results"]["learned"]["from_policy"] for r in reports),
                  flush=True)
    save(out,reports)
    save(cost,times)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--model",type=Path,default=Path("model/correction.json"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path,required=True)
    p.add_argument("--shared",action="store_true")
    run(**vars(p.parse_args()))
