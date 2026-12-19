"""Mine and export a sharp test using one enabled guard at a time."""
import argparse
import json
from pathlib import Path

from .cactus import as_matrix
from .observer import ALPHABET, bad_roots
from verification.structures import decode, independent
from verification.basis import check

SPEC = ("count", (3,4), 1)
GUARDS = ((0,(2,)), (0,(3,)), (0,(4,)), (1,(2,3)), (1,(2,4)))
OTHERS = {(b,s) for b,s in ALPHABET if len(s)>1 and (not b or s==(2,2))}


def code(k):
    return "".join(map(str, k[1])) + "*"*k[0]


def mine():
    for guard in GUARDS:
        found = bad_roots(OTHERS | {guard}, SPEC)
        for rival, (n, tree) in sorted(found.items()):
            graph, _ = decode(tree)
            best, forced = independent(graph)
            t, faces = as_matrix(tree)
            if len(graph) != n or faces[0] != {(0,0),(0,1),(1,0),(1,1)}:
                raise ValueError("bad realization")
            rows = [[] for _ in range(t.m)]
            for r,c,*_ in t.edges:
                rows[r].append(c)
            yield dict(guard=code(guard), rival=code(rival), rows=rows,
                       values=[best,forced[0]])


def build(dst):
    data = list(mine())
    print(check(data))
    dst.parent.mkdir(parents=True,exist_ok=True)
    text = "[\n"+",\n".join(json.dumps(row,separators=(",",":")) for row in data)+"\n]\n"
    if dst.exists():
        if dst.read_text() != text:
            raise ValueError("changed basis, choose a fresh location")
    else:
        dst.write_text(text)
    return check(json.loads(dst.read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/basis/cases.json"))
    build(p.parse_args().out)
