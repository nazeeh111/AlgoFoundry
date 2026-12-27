"""Join or separate the 64 order prefixes in a stable representation."""
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path
from .center_records import check,read,emit


def process(root,folder,mode):
    for name in ("orders","order-times"):
        target=root/(name+".json")
        parts=folder/name
        keys=["".join(q) for n in range(1,5) for q in permutations("AFHW",n)]
        if mode=="unpack":
            book=read(target)
            check(set(keys)==set(book),"noncanonical prefix")
            for k,item in book.items():
                emit(parts/(k+".json"),item)
        check({p.stem for p in parts.glob("*.json")}==set(keys),"wrong file list")
        fresh={k:read(parts/(k+".json")) for k in keys}
        if mode=="pack":
            emit(target,fresh)
        elif name=="orders":
            check(fresh==read(target),"changed chronology")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/centering"))
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("mode",choices=("unpack","compare","pack"))
    process(**vars(p.parse_args()))
