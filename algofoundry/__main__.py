"""Synthesize and verify an exact reduction specified on the command line."""
import argparse
import json
from pathlib import Path
from .core import ROOT
from .matrix import Matrix,synthesize,validate
from .grid import Grid, exact
from .specialize import load_table,specialize
from .proof import lower_bound


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--taps",type=int,nargs="+",help="distinct integer offsets")
    source.add_argument("--matrix",type=Path,help="JSON with name, n inputs, m outputs and [row, column, x, y, z] edges")
    source.add_argument("--mask",type=Path,help="text grid of # active sites and . holes")
    parser.add_argument("--certified",action="store_true",help="use learned integer ranker on supported cactus conflicts only")
    parser.add_argument("--seed",type=int,default=101,help="training seed for a released checkpoint")
    parser.add_argument("--checkpoint",default="echo",choices=["start","dense","sparse","echo","shuffled","repeat","last","restart"])
    parser.add_argument("--attempts",type=int,default=1)
    parser.add_argument("--out",type=Path)
    a=parser.parse_args()
    if a.certified and (a.mask or a.attempts!=1 or a.seed!=101 or a.checkpoint!="echo"):
        parser.error("--certified accepts one matrix or filter without AF3 options")
    if a.attempts<1:
        parser.error("attempts must be positive")
    base=ROOT/"checkpoints/research"/str(a.seed)
    result={"checkpoint":a.checkpoint,"seed":a.seed}
    if a.mask:
        if a.attempts!=1:
            parser.error("the table is a deterministic, single-program grid policy")
        rows=a.mask.read_text().splitlines()
        if not rows or len(set(map(len,rows)))!=1 or set("".join(rows))-set(".#"):
            parser.error("expected a rectangle of # and .")
        grid=Grid.from_pixels((x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=="#")
        t=grid.matrix("mask")
        policy=load_table(base/(a.checkpoint+".table.json"))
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
        if a.certified:
            from .ranker import synthesize_certified
            try:
                p,proof=synthesize_certified(t)
            except ValueError as e:
                parser.error(str(e))
            result=dict(checkpoint="integer",certificate=proof,minimum=len(p["ops"]))
        else:
            p,=synthesize([t],"graph",width=12,weights=base/(a.checkpoint+".af"),
                          attempts=a.attempts,temp=.3)
            if len(t.edges)<=100:
                result["lower_bound"]=lower_bound(t)
    result.update(program=p,depth=validate(t,p),direct=t.direct,additions=len(p["ops"]),
                  saved=t.direct-len(p["ops"]),problem=vars(t))
    if a.out:
        with a.out.open("x") as f:
            json.dump(result,f,indent=2)
            f.write("\n")
        print(f"{t.direct} direct, {len(p['ops'])} synthesized. Coefficients verified.")
    else:
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
