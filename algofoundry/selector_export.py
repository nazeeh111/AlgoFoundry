"""Export all sealed design matrices to an archive for implementation-free replay."""
from pathlib import Path
from dataclasses import asdict
import argparse
import json
import gzip

from .selector_pools import task
from .selector_eval import fingerprint


def export(folder,path):
    matrices = {}
    for filename in sorted(folder.glob("*-*.json")):
        for row in json.loads(filename.read_bytes()):
            for j,case in enumerate(row["instances"]):
                t = task(case["spec"])
                if fingerprint(asdict(t)) != case["matrix_sha256"]:
                    raise ValueError("input changed")
                tag = f'{row["regime"]}-{row["family"]}-{row["index"]}-{j}'
                r = [[] for _ in range(t.m)]
                for i,k,x,y,z in t.edges:
                    if x or y or z:
                        raise ValueError("translated entry")
                    r[i].append(k)
                matrices[tag] = r
    if len(matrices) != 192:
        raise ValueError("missing inputs")
    raw = json.dumps(matrices,sort_keys=True,separators=(",",":")).encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with path.open("xb") as out:
            out.write(gzip.compress(raw,mtime=0))
    if gzip.decompress(path.read_bytes()) != raw:
        raise ValueError("archived input differs")
    print(len(matrices), "independent inputs available in",path)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/selector-test"))
    p.add_argument("--out",type=Path,default=Path("build/selector-matrices.json.gz"))
    args = p.parse_args()
    export(args.src,args.out)
