"""Consolidate per-episode JSON. The verifier rebuilds the full expected roster."""
from argparse import ArgumentParser
import json
from pathlib import Path
from re import fullmatch


def emit(path,data):
    payload=(json.dumps(data,separators=(",",":"),sort_keys=True)+"\n").encode()
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(payload)
    if path.read_bytes()!=payload:
        raise ValueError("changed receipt "+str(path))


def read(path):
    return json.loads(path.read_bytes())


def process(method,part,archive,folder,experiments,timing,inputs,hours):
    directories={"experiments","timing"}
    if part!="source":
        directories.update(("inputs","hours"))
    if method=="pack":
        paths=dict(experiments=experiments,timing=timing,inputs=inputs,hours=hours)
        data={k:{f.stem:read(f) for f in sorted(paths[k].glob("*.json"))} for k in directories}
    else:
        data=read(archive)
    if set(data)!=directories:
        raise ValueError("receipt classes")
    expected={"source":68,"pilot":12,"study":84}[part]
    pattern=r"0|[1-9]\d?" if part=="source" else r"201[3-7]-[01]\d-(pm25|dewpoint)"
    for key,contents in data.items():
        extra={"registry"} if key in ("experiments","timing") else {"load"} if key=="hours" else set()
        cases=set(contents)-extra
        if len(cases)!=expected or not extra<=set(contents) or any(not fullmatch(pattern,x) for x in cases):
            raise ValueError("invalid "+key)
    if method=="pack":
        emit(archive,data)
    else:
        for name,contents in data.items():
            for key,row in contents.items():
                emit(folder/name/(key+".json"),row)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("method",choices=("pack","unpack"))
    p.add_argument("part",choices=("source","pilot","study"))
    p.add_argument("--archive",type=Path,required=True)
    for name in ("folder","experiments","timing","inputs","hours"):
        p.add_argument("--"+name,type=Path)
    process(**vars(p.parse_args()))
