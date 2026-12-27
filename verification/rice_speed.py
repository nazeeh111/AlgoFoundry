"""Verify timing inputs, every numerical receipt, trial roster and summaries.

Timing magnitudes are observations. No speed ordering is required.
"""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from math import isfinite
from pathlib import Path
from random import Random
from statistics import median
import json
import runpy

v=runpy.run_path(str(Path(__file__).with_name("air_data.py")))
check=v["check"]
gold=runpy.run_path(str(Path(__file__).with_name("rice_states.py")))["direct"]


def corpus():
    pilot=v["materials"]("pilot")
    for signal in ("pm25","dewpoint"):
        blocks=[]
        for key,batch in pilot.items():
            if not key.endswith(signal):
                continue
            for row in batch:
                observed=[x for x in row["values"] if x is not None]
                unit=10 if all(x%10==0 for x in observed) else 1
                series=[x//unit for x in observed]
                for start in range(3,len(series)-63,64):
                    data=[]
                    for j in range(start,start+64):
                        d=(series[j]-series[j-1])&65535
                        data.append(2*d if d<32768 else 2*(65535-d)+1)
                    blocks.append(data)
        yield signal,blocks
    rng=Random(3960417)
    rows=[]
    for i in range(256):
        rows.append([min(32768,2**(1+i%16))]*64)
        rows.append([0]*63+[65535])
        rows.append([rng.randrange(1<<16) for j in range(64)])
        rows.append([0 if j%3==0 else 2**(j//4) for j in range(64)])
    yield "stress",rows


def reconstruct():
    reference={}
    payload=sha256()
    for label,blocks in corpus():
        payload.update(f"{label} {len(blocks)}\n".encode())
        price=param=0
        for row in blocks:
            check(len(row)==64,"block size")
            v,k=gold(row,16)
            payload.update((" ".join(str(x) for x in row)+f" {k} {v}\n").encode())
            price+=v
            param+=k
        reference[label]=[len(blocks),(param<<32)+price]
    return payload.hexdigest(),reference


def audit(doc,expected,ref,mode):
    check(expected==doc["payload"],"different block data")
    methods={"read-"+suffix for suffix in ("all","bisect","three","word","half","id","clip")}
    methods.update("join-"+suffix for suffix in ("all","word","half","id","clip"))
    if mode in ("chunks","phase","tiles","mixed"):
        methods.add("read-shift")
        methods.update("read-chunk"+str(2**j) for j in range(2,7))
    if mode=="mixed":
        methods.update(("read-mixed23","join-mixed23","read-mixed24","join-mixed24"))
    if mode in ("tiles","mixed"):
        methods.update(("read-tile23","join-tile23","read-tile24","join-tile24"))
    if mode in ("phase","tiles","mixed"):
        methods.add("read-refresh")
    check(doc["construction"]["bytes"]==545220 and
          all(isfinite(q) and q>=0 for q in doc["construction"].values()),"construction")
    indices=set()
    samples=defaultdict(lambda:defaultdict(list))
    totals=[0.,0.]
    for r in doc["rows"]:
        k,name,trial=r["suite"],r["method"],r["rep"]
        token=(k,name,trial)
        check(token not in indices and r["passes"]>0 and type(r["passes"]) is int and
              r["blocks"]==ref[k][0] and r["receipt"]==ref[k][1],"price, count or duplication")
        indices.add(token)
        d,w=r["cpu"],r["wall"]
        check(isfinite(d) and isfinite(w) and d>=.01249 and w>0,"timing")
        samples[k][name].append(d*1e9/(r["passes"]*r["blocks"]))
        totals[0]+=d
        totals[1]+=w
    check(indices=={(k,name,trial) for k in ref for name in methods for trial in range(9)},"coverage")
    summary={k:{name:round(median(array),2) for name,array in group.items()}
             for k,group in samples.items()}
    check(summary==doc["median_ns"],"wrong median")
    return dict(trials=len(indices),seconds=totals,median_ns=summary)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path)
    p.add_argument("--chunks",type=Path)
    p.add_argument("--phase",type=Path)
    p.add_argument("--tiles",type=Path)
    p.add_argument("--mixed",type=Path)
    a=p.parse_args()
    check(any(vars(a).values()),"at least one input required")
    digest,ref=reconstruct()
    print("Reference blocks",digest,ref)
    for mode,file in vars(a).items():
        if file:
            data=audit(json.loads(file.read_bytes()),digest,ref,mode)
            print(mode,data["trials"],data["seconds"])
