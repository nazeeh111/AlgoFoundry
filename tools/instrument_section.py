"""Split a published instrument inference job by position, without changing any actor.

Build a separate copy of the positive list from isolate_instruments.py.
The full inputs, ordering, manifest and seed stay identical. Only the
outer iterator is sliced. Each job uses separate output folders. The
panel verifier operates on the complete union using the original code.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

ORIGINAL="8c9856d45302a2a3634a3592f096270d3ce14871013b1aa41b39f106b2146f61"
PATH="bench/instrument_panel.py"


def check(ok,why):
    if not ok:
        raise ValueError(why)


def put(path,payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with path.open("xb") as f:
            f.write(payload)
    check(not path.is_symlink() and path.read_bytes()==payload,"different copy "+str(path))


def construct(base,out,first,end):
    manifest=json.loads((base/"FILES.json").read_bytes())
    payload=json.loads((base/"inputs.json").read_bytes())
    check(0<=first<end<=len(payload["tasks"]),"indices out of range")
    check(manifest[PATH]==ORIGINAL,"different driver revision")
    check(base.resolve()!=out.resolve() and not out.is_symlink(),"require a separate inference root")
    check(not out.exists() or not any(t.is_symlink() for t in out.rglob("*")),"symlinks in destination")
    for key,expected in sorted(manifest.items()):
        path=Path(key)
        check(path.parts and not path.is_absolute() and ".." not in path.parts and
              path.as_posix()==key,"invalid member")
        data=(base/path).read_bytes()
        check(sha256(data).hexdigest()==expected,"checksum "+key)
        if key==PATH:
            prev=b"    for i,r in enumerate(data,1):\n"
            this=f"    for i,r in enumerate(data[{first}:{end}],{first+1}):\n".encode()
            check(data.count(prev)==1 and this not in data,"unexpected task loop")
            edited=data.replace(prev,this)
            check(edited.replace(this,prev)==data,"change outside iterator")
            data=edited
            manifest[key]=sha256(data).hexdigest()
        put(out/key,data)
    record=(json.dumps(manifest,separators=(",",":"),sort_keys=True)+"\n").encode()
    put(out/"FILES.json",record)
    check({f.relative_to(out).as_posix() for f in out.rglob("*") if f.is_file()}
          ==set(manifest)|{"FILES.json"},"non-manifest file")
    print(payload["seed"],first,end,ORIGINAL,manifest[PATH],sha256(record).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("base","out"):
        p.add_argument("--"+name,type=Path,required=True)
    for name in ("first","end"):
        p.add_argument("--"+name,type=int,required=True)
    construct(**vars(p.parse_args()))
