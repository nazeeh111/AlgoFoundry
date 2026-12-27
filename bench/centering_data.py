"""Compile the response to moving a beam's initial center. No terminal prices."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.centering import Chart, CHARTS, UNIT, descriptors
from algofoundry.fields import Field
from algofoundry.rounding import frame
from algofoundry.signed_fields import SignedField
from algofoundry.response_solver import real
from algofoundry.train_correction import clock, duration, read, save
from algofoundry.two_attempts import require

GROUPS = ("heat","aperture","wave","fringe")


def digest(row):
    return sha256(json.dumps(row,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def strip():
    for key in read("results/fields/run.json")["keys"]:
        r = read("results/fields/cases/"+key+".json")
        yield dict(key=key,spec=r["spec"],bits=r["reference"]["bits"])
    for key in read("results/signed/run.json")["keys"]:
        r = read("results/signed/reference/"+key+".json")["proof"]
        yield dict(key=key,spec=r["spec"],bits=r["bits"])


def spec_for(r):
    kind = Field if r["spec"]["family"] in GROUPS[:2] else SignedField
    return kind.parse(r["spec"])


def encode(r,unit=UNIT):
    """One exact partition per geometry, indexed by physical filter."""
    require(set(r)=={"key","spec","bits"},"unexpected source information")
    s = spec_for(r)
    opt = real(s)[0]
    g = 1 << r["bits"]
    raw = frame(opt)
    candidates = {}
    spans = []
    work = []
    for name in CHARTS:
        chart = Chart.build(opt,r["bits"],name,unit,raw)
        segments = []
        count = 0
        for l,h,pair in chart.segments():
            count += 1
            a,b = [candidates.setdefault(p.coords,len(candidates)) for p in pair]
            require(a!=b and l==(segments[-1][0]+1 if segments else 0),"coverage")
            if segments and segments[-1][1:]==[a,b]:
                segments[-1][0] = h
            else:
                segments.append([h,a,b])
        require(segments[-1][0]==2*unit,"truncated parameter range")
        spans.append(segments)
        work.append(count)
    return dict(key=r["key"],source=digest(r),unit=unit,features=descriptors(raw,g),
                limit=int(opt.limit*g),coords=list(candidates),ranges=spans,cells=work)


def run(inputs,out,timing):
    data = read(inputs)
    require(len({r["key"] for r in data})==len(data),"repeated training input")
    out.mkdir(exist_ok=True,parents=True)
    timing.mkdir(exist_ok=True,parents=True)
    for j,r in enumerate(data,1):
        name = r["key"]+".json"
        require(Path(name).name==name and name[0]!=".","invalid example name")
        f,t = out/name,timing/name
        if t.exists():
            prior = read(f)
            require(prior["source"]==digest(r) and prior["unit"]==UNIT and
                    digest(prior)==read(t)["receipt"],"changed trace")
        else:
            stamp = clock()
            item = encode(r)
            costs = duration(stamp)
            save(f,item)
            save(t,dict(receipt=digest(item),work=costs))
        if j%12==0:
            print("compiled",j,r["key"],flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--strip",type=Path)
    p.add_argument("--inputs",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--timing",type=Path)
    args=p.parse_args()
    if args.strip:
        save(args.strip,list(strip()))
    else:
        require(args.inputs and args.out and args.timing,"missing input or output")
        run(args.inputs,args.out,args.timing)
