"""Synthesize and verify an exact reduction specified on the command line."""
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .core import ROOT
from .matrix import Matrix,synthesize,validate
from .grid import Grid,exact
from .specialize import load_table,specialize,verified_table
from .proof import lower_bound


def solve(a,tmp):
    base=ROOT/"checkpoints/research"/str(a.seed)
    file=base/(a.checkpoint+".af")
    result={"checkpoint":a.checkpoint,"seed":a.seed}
    if a.weights:
        from .weights import restore
        file=tmp
        digest=restore(a.weights,file)
        result={"checkpoint":a.weights.name,"native_sha256":digest}
    if a.mask:
        rows=a.mask.read_text().splitlines()
        if not rows or len(set(map(len,rows)))!=1 or set("".join(rows))-set(".#"):
            raise ValueError("expected a rectangle of # and .")
        grid=Grid.from_pixels((x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=="#")
        t=grid.matrix("mask")
        policy=verified_table(file) if a.weights else load_table(base/(a.checkpoint+".table.json"))
        p,choices=specialize(grid,policy,"mask")
        reference,certificate=exact(grid,"mask")
        result.update(selected=choices,optimal_program=reference,certificate=certificate,
                      minimum=len(reference["ops"]))
    else:
        if a.taps:
            t=Matrix("filter",1,1,tuple((0,0,x,0,0) for x in sorted(a.taps)))
        else:
            data=json.loads(a.matrix.read_text())
            t=Matrix(data["name"],data["n"],data["m"],tuple(map(tuple,data["edges"])))
        if a.boundary:
            from .boundary import compile_program
            p,proof=compile_program(t)
            result=dict(checkpoint="boundary.json",certificate=proof,minimum=len(p["ops"]))
        elif a.certified or a.priority:
            from .ranker import CONFIG,synthesize_certified
            path=a.priority or CONFIG
            p,proof=synthesize_certified(t,path)
            result=dict(checkpoint=path.name,certificate=proof,minimum=len(p["ops"]))
        else:
            p,=synthesize([t],"graph",width=12,weights=file,attempts=a.attempts,temp=.3)
            if len(t.edges)<=100:
                result["lower_bound"]=lower_bound(t)
    result.update(program=p,depth=validate(t,p),direct=t.direct,additions=len(p["ops"]),
                  saved=t.direct-len(p["ops"]),problem=vars(t))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--taps",type=int,nargs="+",help="distinct integer offsets")
    source.add_argument("--matrix",type=Path,help="JSON with name, n inputs, m outputs and [row, column, x, y, z] edges")
    source.add_argument("--mask",type=Path,help="text grid of # active sites and . holes")
    policy=parser.add_mutually_exclusive_group()
    policy.add_argument("--certified",action="store_true",help="learned integer ranker on cactus conflicts only")
    policy.add_argument("--boundary",action="store_true",help="compiled learned boundary program for cactus conflicts")
    policy.add_argument("--priority",type=Path,help="load and certify a fitted priority JSON")
    policy.add_argument("--weights",type=Path,help="load an AF3 Safetensors file")
    parser.add_argument("--seed",type=int,choices=[101,211,307,401,503],default=101)
    parser.add_argument("--checkpoint",default="echo",choices=["start","dense","sparse","echo","shuffled","repeat","last","restart"])
    parser.add_argument("--attempts",type=int,default=1)
    parser.add_argument("--out",type=Path)
    a=parser.parse_args()
    if (a.boundary or a.certified or a.priority or a.weights) and (a.seed!=101 or a.checkpoint!="echo"):
        parser.error("select a checkpoint or specify a separate model file")
    if (a.boundary or a.certified or a.priority) and (a.mask or a.attempts!=1):
        parser.error("a certified ranker accepts one matrix or filter without restarts")
    if a.attempts<1 or (a.mask and a.attempts!=1):
        parser.error("attempts must be positive, and exactly one on a mask")
    try:
        if a.weights:
            (ROOT/"build").mkdir(exist_ok=True)
            with NamedTemporaryFile(dir=ROOT/"build",prefix="inference-",suffix=".af",
                                    delete=False) as scratch:
                path=Path(scratch.name)
            try:
                result=solve(a,path)
            finally:
                path.unlink(missing_ok=True)
        else:
            result=solve(a,None)
        if a.out:
            with a.out.open("x") as f:
                json.dump(result,f,indent=2)
                f.write("\n")
            print(f"{result['direct']} direct, {result['additions']} synthesized. Coefficients verified.")
        else:
            print(json.dumps(result,indent=2))
    except (ValueError,KeyError,TypeError,OSError) as err:
        parser.error(str(err))


if __name__=="__main__":
    main()
