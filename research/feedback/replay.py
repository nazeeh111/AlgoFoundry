"""Repeat the exposed 642-case development sequence. Use the checkout root."""
from argparse import ArgumentParser
from pathlib import Path
from time import process_time,perf_counter
import gzip
import json
import os
import runpy
import sys

# Each intermediate numerical table is produced before its consumers.
# Compare only after a script finishes. Never restore a reference to scratch.
STEPS=(("signed",None),("final_sensor",None),("dev","basic-choices"),("occupancy","occ"),
       ("extra","extra-choices"),("ticket","ticket-out"),("repair","repair-comparison"),
       ("cells","cells-summary"),("rect","rect"),("optimistic","optimistic"),("forward","forward"),
       ("deletion","deletion"),("loo-direct",None),("learning","learning"))


def scrub(name,values):
    if name=="forward":
        for block in values.values():
            for record in block["methods"].values():
                t=record.pop("time")
                if t<0:
                    raise ValueError("negative timer")
    return values


def verify(path,key):
    gold=json.loads(gzip.decompress(Path("results/development/feedback.json.gz").read_bytes()))
    a=scrub(key,json.loads(path.read_bytes()))
    if key=="optimistic":
        # The exploratory archive predates the diagnostic upper field.
        # Current uncapped training records it even though it never
        # uses it for ordering or truncation. Check before projecting.
        count=0
        for record in a.values():
            limit=2*462
            for step in record["history"]:
                value=step.pop("upper")
                if type(value) is not int or not step["loss"]<=value<=limit:
                    raise ValueError("invalid incumbent bound")
                limit=value
                count+=1
        if count!=72:
            raise ValueError("unexpected diagnostic count")
    b=scrub(key,gold[key])
    if a!=b:
        raise ValueError("result differs in "+key)


def run(out):
    if not __debug__:
        raise ValueError("the pilot uses Python assertions")
    out.mkdir(parents=True,exist_ok=False)
    os.environ["AF_PILOT_OUT"]=str(out)
    for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
        os.environ[key]="1"
    sys.path.insert(0,str(Path.cwd()))
    root=Path(__file__).resolve().parent
    sys.path.insert(0,str(root))
    costs={}
    for script,result in STEPS:
        a,b=process_time(),perf_counter()
        runpy.run_path(str(root/(script+".py")),run_name="__main__")
        costs[script]=dict(cpu=process_time()-a,wall=perf_counter()-b)
        if result:
            verify(out/(result+".json"),result)
        print("Verified",script,costs[script],flush=True)
        (out/"time.json").write_text(json.dumps(costs,sort_keys=True)+"\n")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    run(parser.parse_args().out)
