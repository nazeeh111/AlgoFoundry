"""A posteriori tolerance profile for the recorded r=48 width.

Only one integral first coordinate can possibly meet the cap through
depth 120. Seek its best second coordinate at each of 20 depths.
"""
from pathlib import Path
from time import perf_counter,process_time
import argparse

from .compressed import Compressed
from .scan_search import read,save


def design(frozen):
    n=frozen["width"]
    # The first coordinate of the 102-bit witness also works one bit
    # earlier in the real second-coordinate problem.
    v=frozen["p32"]["certificate"]["integer"][0]//2
    p=72
    model=Compressed(n,p)
    C=1<<120
    orig=v<<19
    median=[model.median(orig+j,C) for j in (-1,0,1)]
    root=model.level(orig,C,median[1])
    integers=[]
    for a in range(101,121):
        x=v<<(a-101)
        y=root/(1<<(120-a))
        w=min((y.__floor__(),y.__ceil__()),key=lambda w:model.cost(x,w,1<<a))
        integers.append(w)
    return dict(width=n,precision=p,radius=model.K,terms=model.J+1,
                real=frozen["p32"]["certificate"]["real"],v=v,medians=median,
                second=integers,later=frozen["p16"]["certificate"]["integer"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--cost",type=Path)
    cli.add_argument("--input",type=Path,default=Path("results/compressed/critical-48-1.json"))
    opts=cli.parse_args()
    start=process_time(),perf_counter()
    cert=design(read(opts.input))
    opts.out.parent.mkdir(exist_ok=True,parents=True)
    save(opts.out,cert)
    print(cert["width"],cert["terms"],cert["medians"],flush=True)
    if opts.cost:
        save(opts.cost,dict(cpu=process_time()-start[0],wall=perf_counter()-start[1]))
