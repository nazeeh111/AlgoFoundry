"""Deterministic Safetensors export and independent interoperability test."""
from __future__ import annotations
import argparse
import json
import struct
from pathlib import Path
import numpy as np

from .core import ROOT
from .graph import load,save,NAMES
from .specialize import verified_table, load_table
from .matrix import Matrix,synthesize

MAIN = ROOT/"checkpoints/research/101"


def pack(checkpoint, dst):
    arrays = load(checkpoint)
    header = {"__metadata__":{"format":"np", "architecture":"AF3", "license":"mit"}}
    payload = bytearray()
    for key,array in zip(NAMES,arrays,strict=True):
        begin = len(payload)
        payload.extend(array.astype("<f8").tobytes())
        header[key] = dict(dtype="F64",shape=list(array.shape),data_offsets=[begin,len(payload)])
    raw = json.dumps(header,sort_keys=True,separators=(",",":")).encode()
    raw += b" "*(-len(raw)%8)
    dst.write_bytes(struct.pack("<Q",len(raw))+raw+payload)


def restore(path, destination):
    """Convert one public AF3 Safetensors checkpoint to the native format."""
    from safetensors.numpy import load_file
    from .graph import init
    tensors=load_file(str(path))
    if set(tensors)!=set(NAMES):
        raise ValueError("unexpected AF3 tensor names")
    arrays=[]
    for name,template in zip(NAMES,init(0),strict=True):
        a=tensors[name]
        if a.shape!=template.shape or a.dtype!=np.float64 or not np.isfinite(a).all():
            raise ValueError(f"bad AF3 array {name}")
        arrays.append(a)
    return save(arrays,destination)


def verify(path, scratch):
    from safetensors.numpy import load_file
    tensors=load_file(str(path))
    expected=load(MAIN/"echo.af")
    if set(tensors)!=set(NAMES):
        raise ValueError("wrong tensor names")
    for name,reference in zip(NAMES,expected,strict=True):
        if tensors[name].dtype!=np.float64 or not np.array_equal(tensors[name],reference):
            raise ValueError(f"{name} did not round-trip")
    scratch.mkdir(exist_ok=True,parents=True)
    out=scratch/"from-hub.af"
    restore(path,out)
    if out.read_bytes()!=(MAIN/"echo.af").read_bytes():
        raise ValueError("canonical AF3 mismatch")
    scores=verified_table(out)
    if scores!=load_table(MAIN/"echo.table.json"):
        raise ValueError("wrong priority table")
    t=Matrix("example",1,1,tuple((0,0,i,0,0) for i in (0,1,3,5,6,8,10,11,13)))
    p,=synthesize([t],"graph",weights=out)
    return dict(arrays=len(tensors),parameters=sum(a.size for a in expected),
                table=len(scores),ordered_checks=65536,example=p)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"model/model.safetensors")
    parser.add_argument("--verify-only",action="store_true")
    opts=parser.parse_args()
    if not opts.verify_only:
        opts.out.parent.mkdir(exist_ok=True,parents=True)
        pack(MAIN/"echo.af",opts.out)
    print(json.dumps(verify(opts.out,ROOT/"build"),indent=2))
