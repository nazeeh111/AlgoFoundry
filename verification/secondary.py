"""Rebuild the secondary discoveries outside the release and compare evidence."""
import argparse
import json
import gzip
from pathlib import Path
import time

from algofoundry import basis,compress,compress_test,cycle_experiment,forest_audit
from algofoundry import observer,repair,teaching_pair
from algofoundry.evaluation import PRIMARY
from algofoundry.experiment import write
from algofoundry.specialize import verified_table
from .replicate import ensure,clean
from .pair import verify
from .teaching import run as teaching


def compare(original,replica,skip=()):
    files=0
    for a in sorted(original.rglob("*")):
        if not a.is_file() or a.name in skip:
            continue
        b=replica/a.relative_to(original)
        ensure(b.is_file(),f"missing {b}")
        if a.suffix==".json":
            x,y=(clean(json.loads(f.read_bytes())) for f in (a,b))
        elif a.suffix==".gz":
            x,y=(gzip.decompress(f.read_bytes()) for f in (a,b))
        else:
            x,y=a.read_bytes(),b.read_bytes()
        ensure(x==y,f"mismatch in {b}")
        files+=1
    print("matched",files,original.name,"artifacts",flush=True)
    return files


def run(dst,parts):
    start=time.process_time()
    archive=Path("results")
    dst=dst.resolve()
    if archive.resolve()==dst or archive.resolve() in dst.parents:
        raise ValueError("choose a separate build directory")
    dst.mkdir(parents=True,exist_ok=True)
    counts={}
    if "rank" in parts:
        basis.build(dst/"basis/cases.json")
        compress.train(dst/"compression")
        compress_test.run(dst/"compression",dst/"composition")
        write(dst/"composition/teaching.json",teaching(dst/"compression"))
        teaching_pair.train(dst/"pair")
        teaching_pair.evaluate(dst/"pair")
        verify(dst/"pair")
        for k in ("basis","compression","composition","pair"):
            counts[k]=compare(archive/k,dst/k)
    if "forest" in parts:
        repair.run(dst/"forest")
        forest_audit.main(dst/"forest")
        counts["forest"]=compare(archive/"forest",dst/"forest")
    if "cycle" in parts:
        folder=dst/"cycles"
        folder.mkdir(exist_ok=True)
        obs=dst/"observers"
        observer.run(obs)
        prior=verified_table(PRIMARY/"echo.af")
        write(folder/"obstruction.json",cycle_experiment.witness(prior))
        features=cycle_experiment.layer_check(obs,prior)
        base=dst if "forest" in parts else archive
        actors=cycle_experiment.cycle_transfer(base/"forest")
        write(folder/"audit.json",dict(features=features,transfer=actors))
        counts["observers"]=compare(archive/"observers",obs)
        counts["cycles"]=compare(archive/"cycles",folder,skip={"subalphabet.txt"})
    write(dst/"comparison.json",counts)
    print("reproduced",sum(counts.values()),"records across",len(counts),
          "directories in",round(time.process_time()-start,2),"parent CPU s")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/reproduced"))
    p.add_argument("--parts",nargs="+",choices=["rank","forest","cycle"],
                   default=["rank","forest","cycle"])
    a=p.parse_args()
    run(a.out,a.parts)
