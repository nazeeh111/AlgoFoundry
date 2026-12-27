"""Construct offline lessons only from already published trial tables."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
from pathlib import Path
from algofoundry.committee import pack
from algofoundry.train_correction import read
from algofoundry.two_attempts import require
from .air_certificates import flatten
from .trial_training import source


def lessons():
    rows,labels,groups=source(Path("results/centering"))
    for i,group in enumerate(groups):
        level=sum(i>=b for b in (18,36,52))
        yield "numerical",str(i),level,[rows[j] for j in group],[labels[j] for j in group],"pilot/"+str(i)
    for part in ("pilot","study"):
        doc=read(Path(f"results/experiment-order/{part}.json"))
        rows,labels,groups,keys=flatten(doc)
        seed=doc["experiments"]["registry"]["seed"]
        for k,group in zip(keys,groups,strict=True):
            level=4 if part=="pilot" else (5 if k.endswith("pm25") else 6)
            yield part,k,level,[rows[j] for j in group],[labels[j] for j in group],seed+"/"+k


def training(out):
    stream=StringIO()
    blocks=list(lessons())
    print(len(blocks),file=stream)
    for part,key,level,rows,ys,seed in blocks:
        print(part,key,level,file=stream)
        items,fit=pack(stream,rows,seed)
        require(len(items)==sum(map(len,ys)),"incomplete label data")
        print(*(int(ys[i][j]) for i,j in items),file=stream)
    payload=stream.getvalue().encode()
    if not out.exists():
        with out.open("xb") as f:
            f.write(payload)
    require(out.read_bytes()==payload,"training version changed")
    print("lessons",len(blocks),"bytes",len(payload),"digest",sha256(payload).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    training(p.parse_args().out)
