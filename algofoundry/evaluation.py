"""Fixed evaluation panels. Each file is self-contained, checked, and resumable."""
from __future__ import annotations
import argparse
import csv
from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path
import time
from .core import ROOT
from .integrity import bind, manifest
from .replay import cutoffs
from .grid import exact, from_faces, verify_cover, corners, neighbors
from .matrix import Matrix, synthesize, validate
from .specialize import choose, signatures, load_table
from .splits import grid_panel, general_panel, external_panel, GRID_FAMILIES, GENERAL

WEIGHTS = ROOT/"checkpoints/research"
FROZEN = ROOT/"checkpoints/frozen"
PRIMARY = WEIGHTS/"101"
SEEDS = (101,211,307,401,503)
ACTORS = ("start","dense","sparse","echo","repeat","shuffled","restart","last")


def dumps(x):
    return json.dumps(x, separators=(",",":"),sort_keys=True,allow_nan=False)


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def output(path, producer):
    """Never overwrite completed scores. Check both contents and completion receipt."""
    path.parent.mkdir(parents=True,exist_ok=True)
    receipt = path.with_suffix(".sha256")
    run_id=checksum((path.parent/"manifest.json").read_bytes())
    if path.exists() or receipt.exists():
        if not (path.exists() and receipt.exists() and
                checksum(gzip.decompress(path.read_bytes()))+" "+run_id==receipt.read_text().strip()):
            raise RuntimeError(f"inspect partial effects at {path} and use a fresh output directory")
        print("verified",path,flush=True)
        return
    started=time.monotonic()
    rows = producer()
    raw = "".join(dumps(r)+"\n" for r in rows).encode()
    if not raw:
        raise ValueError("empty panel")
    with path.open("xb") as file:
        file.write(gzip.compress(raw,compresslevel=6,mtime=0))
    if gzip.decompress(path.read_bytes())!=raw:
        raise IOError("write mismatch")
    receipt.write_text(checksum(raw)+" "+run_id+"\n")
    print("sealed",path,len(raw),round(time.monotonic()-started,2),flush=True)


def read(path):
    data = gzip.decompress(path.read_bytes())
    if checksum(data)+" "+checksum((path.parent/"manifest.json").read_bytes())!=path.with_suffix(".sha256").read_text().strip():
        raise ValueError(f"record changed {path}")
    return [json.loads(row) for row in data.splitlines()]


def tables():
    maps={}
    for seed in SEEDS:
        for phase in ACTORS:
            actor=f"{seed}-{phase}"
            root=WEIGHTS/str(seed)
            meta=json.loads((root/"run.json").read_text())["checkpoints"][phase]
            path=root/(phase+".table.json")
            if checksum(path.read_bytes())!=meta["table_sha256"]:
                raise ValueError("invalid table")
            maps[actor]=load_table(path)
    maps["frequency"]={k:0 for k in signatures()}
    maps["min_degree"]={k:-len(k) for k in signatures()}
    maps["neighbor"]={k:-100*len(k)+sum(k) for k in signatures()}
    return maps


def case_grid(name,g,seed,maps,permutations=1):
    t=g.matrix(name,seed)
    if len(t.edges)<=32 or t.n==1 or t.m==1:
        raise ValueError("overlap risk")
    t0=time.process_time_ns()
    best,cert=exact(g,name,seed)
    optimum_us=(time.process_time_ns()-t0)//1000
    faces=g.faces
    free=verify_cover(faces,cert["matching"],cert["cover"])
    if set(cert["selected"])!=free or len(best["ops"])!=t.direct-len(free):
        raise ValueError("invalid exact oracle")
    selections={}
    timings={}
    repeats={}
    for key,tab in maps.items():
        t0=time.process_time_ns()
        picked=choose(g,tab,seed)
        timings[key]=(time.process_time_ns()-t0)//1000
        p=from_faces(g,picked,name,seed)
        if len(p["ops"])<len(best["ops"]):
            raise ValueError("beaten proof")
        selections[key]=picked
        if key in ("101-echo","101-dense","frequency","min_degree","neighbor"):
            repeats[key]=[len(choose(g,tab,seed+7919*j)) for j in range(1,permutations)]
    return dict(name=name,labels=seed,source=g.source,bonds=sorted(g.bonds),
                instance=checksum(t.encode().encode()),direct=t.direct,faces=len(faces),
                optimum=len(best["ops"]),certificate=cert,selections=selections,
                relabelled_savings=repeats,choice_cpu_us=timings,exact_with_check_us=optimum_us)


def evaluate_grids(panel, maps, permutations=1):
    seen=set()
    for name,g,seed in panel:
        token=g.bonds
        if token in seen:
            raise ValueError("duplicate mask")
        seen.add(token)
        yield case_grid(name,g,seed,maps,permutations)


def external():
    maps=tables()
    keep=["frequency","min_degree","neighbor","101-start","101-dense","101-sparse","101-echo"]
    for name,g,seed in external_panel():
        yield case_grid(name,g,seed,{k:maps[k] for k in keep})


def native_run(tasks,methods):
    records=[{"problem":asdict(t),"direct":t.direct,"solutions":{}} for t in tasks]
    for label,policy,kwargs in methods:
        ps=synthesize(tasks,policy,**kwargs)
        for r,p in zip(records,ps,strict=True):
            if "budget" in kwargs and p["states"]>1+kwargs["budget"]*len(r["problem"]["edges"]):
                raise ValueError("resource cap exceeded")
            if p["curve"][-1][1]!=len(p["ops"]):
                raise ValueError("wrong incumbent")
            if "times" in p and (len(p["times"])!=len(p["curve"]) or p["times"]!=sorted(p["times"])):
                raise ValueError("invalid timeline")
            r["solutions"][label]=p
    if all("times" in p for p in records[0]["solutions"].values()):
        for t,r in zip(tasks,records,strict=True):
            r["cutoffs"]=cutoffs(t,r["solutions"])
    return records


def unrestricted_grid(family):
    cases=list(grid_panel(family))
    tasks=[g.matrix(name,seed) for name,g,seed in cases]
    methods=[("final","graph",dict(weights=PRIMARY/"echo.af",width=512)),
             ("dense","graph",dict(weights=PRIMARY/"dense.af",width=512)),
             ("frequency","greedy",dict(width=512)),
             ("min_degree","conflict",dict(width=512)),
             ("frozen_local","local",dict(weights=FROZEN/"local.af",width=512))]
    records=native_run(tasks,methods)
    tab=tables()
    for r,(_,g,seed) in zip(records,cases,strict=True):
        src,_=g.labels(seed)
        for label,key in [("final","101-echo"),("dense","101-dense"),
                          ("frequency","frequency"),("min_degree","min_degree")]:
            sel=choose(g,tab[key],seed)
            expected=[sorted(src[v] for v in corners(cell) if v in src) for cell in sel]
            p=r["solutions"][label]
            if expected!=[m[1:3] for m in p["trace"]] or any(m[0] for m in p["trace"]):
                raise ValueError(f"specialization mismatch on {p['task']} {label}")
    return records


def common_methods():
    methods=[("frequency","greedy",{}),("conflict","conflict",{}),("random","random",{}),
             ("two_step","look",{}),("remaining_mass","mass",{}),
             ("frozen_local","local",dict(weights=FROZEN/"local.af")),
             ("frozen_residual","net",dict(weights=FROZEN/"residual.af"))]
    for seed in SEEDS:
        for label in ("start","dense","sparse","echo","shuffled","repeat"):
            methods.append((f"{seed}-{label}","graph",dict(weights=WEIGHTS/str(seed)/(label+".af"))))
    return [(label,policy,dict(width=12,seed=1729,**args)) for label,policy,args in methods]


def agents():
    methods=[
        ("frequency_starts","greedy",dict(temp=.15)),
        ("frozen_starts","local",dict(weights=FROZEN/"local.af",temp=.4)),
        ("dense_starts","graph",dict(weights=PRIMARY/"dense.af",temp=.3)),
        ("final_starts","graph",dict(weights=PRIMARY/"echo.af",temp=.3)),
        ("uct","uct",dict(temp=.15)),("adaptive","adapt",{}),
        ("beam","beam",dict(beam=4)),("rollout","roll",{})]
    return [(name,policy,dict(width=12,seed=1729,attempts=4096,budget=3,timeline=True,**args))
            for name,policy,args in methods]


def tasks_for(family, limited=False):
    if family in GRID_FAMILIES:
        tasks=[g.matrix(name,seed) for name,g,seed in grid_panel(family)]
    else:
        tasks=list(general_panel(family))
    if any(len(t.edges)<=32 or (t.n==t.m==1) for t in tasks):
        raise ValueError("failed separation")
    return tasks[:24] if limited else tasks


def run(destination,parts):
    bind(destination/"manifest.json",manifest())
    if "grid" in parts:
        maps=tables()
        for f in GRID_FAMILIES:
            output(destination/(f+".jsonl.gz"),lambda:evaluate_grids(grid_panel(f),maps,4))
            output(destination/(f+"-native.jsonl.gz"),lambda:unrestricted_grid(f))
        output(destination/"shift.jsonl.gz",lambda:evaluate_grids(grid_panel("shift",24),maps))
        output(destination/"coast.jsonl.gz",external)
    if "general" in parts:
        for f in GENERAL:
            output(destination/(f+".jsonl.gz"),lambda:native_run(tasks_for(f),common_methods()))
    if "search" in parts:
        for f in GRID_FAMILIES+GENERAL:
            output(destination/(f+"-search.jsonl.gz"),
                   lambda:native_run(tasks_for(f,limited=True),agents()))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("build/final"))
    parser.add_argument("--parts",nargs="+",choices=["grid","general","search"],
                        default=["grid","general","search"])
    a=parser.parse_args()
    run(a.out,a.parts)


if __name__=="__main__":
    main()
