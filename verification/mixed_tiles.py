"""Check all-integer block choices on the already exposed 512 layouts.

Both executables receive only the same physical specification. Earlier
dyadic or path prices enter only after the two independent solves.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import StringIO
from itertools import product
from math import prod
from pathlib import Path
from subprocess import run
from zipfile import ZipFile
import csv
import json

ROOT=Path("results/tiles")
STUDY="bc6cc590fb361e9279a05744f987afff0c88b82ddc4ede1f2f5772bfff877963"
LABELS=("prefixes","sections","candidates","lower_cuts","plateaus","leaves")


def require(test,reason):
    if not test:
        raise ValueError(reason)


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def physical(rows):
    return "".join(" ".join(map(str,(r["kind"],r["n"],r["capacity"],len(r["weights"]),
                           *r["weights"])))+"\n" for r in rows).encode()


def records():
    file=ROOT/"study.zip"
    require(sha256(file.read_bytes()).hexdigest()==STUDY,"different source cases")
    cases=[]
    with ZipFile(file) as study:
        manifest=json.loads(study.read("certificate.json"))
        for name,stamp in sorted(manifest["registry"]):
            blob=study.read("catalog/"+name+".json")
            require(sha256(blob).hexdigest()==stamp,"catalog changed")
            item=json.loads(blob)
            for j,(r,labels) in enumerate(zip(item["rows"],item["table"],strict=True)):
                cases.append((name+"-"+str(j),r,labels))
    require(len(cases)==512 and len(set(k for k,_,_ in cases))==512,"wrong population")
    return cases


def invoke(command,rows):
    raw=run(list(map(str,command)),input=physical(rows),stdout=-1,check=True)
    lines=raw.stdout.splitlines()
    require(len(lines)==len(rows),"missing output")
    return lines


def literal(row):
    kind,n,w=row["kind"],row["n"],row["weights"]
    def yes(x):
        if kind=="line": return sum(a*b for a,b in zip(x,w))<=n
        if kind=="ball": return sum(a*a*b for a,b in zip(x,w))<=n
        if kind=="rotor": return sum(a*(a+1)*b for a,b in zip(x,w))<=2*n
        return prod(1+a*b for a,b in zip(x,w))<=n
    return [x for x in product(*(range(n//a+1) for a in w)) if yes(x)]


def small(solver,oracle):
    queries=[]
    expected=[]
    for kind in ("line","ball","rotor","cross"):
        for n in (4,7,9,12):
            for weights in ([1],[1,1],[3,1],[1,3,2],[2,1,2],[1,2,3,2]):
                r=dict(kind=kind,n=n,weights=weights)
                points=literal(r)
                lengths=[max(v)+1 for v in zip(*points)]
                limits=[range(1,h+1) for h in lengths]
                candidates=[]
                for t in product(*limits):
                    entries=len({tuple(x//s for x,s in zip(pt,t)) for pt in points})
                    candidates.append((entries,entries*prod(t),t))
                powers=[]
                for t in product(*([1<<k for k in range((h-1).bit_length()+1)] for h in lengths)):
                    entries=len({tuple(x//s for x,s in zip(pt,t)) for pt in points})
                    powers.append((entries,entries*prod(t),t))
                for cap in sorted({len(points),len(points)+1,2*len(points),3*len(points)}):
                    fits=[c for c in candidates if c[1]<=cap]
                    binary=min(c for c in powers if c[1]<=cap)
                    queries.append(dict(r,capacity=cap))
                    expected.append((len(points),min(fits),binary,len(fits)))
    # Exercise the inclusive top array index with 301 admissible sides.
    for n,cap in ((300,301),(300,512)):
        queries.append(dict(kind="line",n=n,capacity=cap,weights=[1]))
        allowed=[((301+s-1)//s,((301+s-1)//s)*s,(s,)) for s in range(1,302)
                 if ((301+s-1)//s)*s<=cap]
        answer=(1,512,(512,)) if cap==512 else (301,301,(1,))
        expected.append((301,min(allowed),answer,len(allowed)))
    for flags in ([],["--separate"],["--untrimmed"],["--ascending"],["--dyadic"]):
        for line,(size,answer,binary,_) in zip(invoke([solver,*flags],queries),expected,strict=True):
            values=list(map(int,line.split()))
            if "--dyadic" in flags:answer=binary
            require(values[:-6]==[size,answer[0],answer[1],*answer[2]],"incorrect small optimum")
    if oracle:
        for line,(size,answer,_,count) in zip(invoke([oracle],queries),expected,strict=True):
            d=len(answer[2])
            values=list(map(int,line.split()[:5+d]))
            require(values[:3+d]==[size,answer[0],answer[1],*answer[2]] and values[-1]==count,
                    "incorrect reference enumeration")
    for driver in [solver]+([oracle] if oracle else []):
        for bad in (b"",b"wrong 6 64 2 1 1",b"line 6 -1 2 1 1",b"rotor 1 50 1 1",
                    b"cross 6 1 2 1 2",b"line 12 100 3 1 2",b"ball 4 32 2 1 0"):
            test=run([str(driver)],input=bad,stdout=-1,stderr=-1)
            require(test.returncode==2 and not test.stdout,"invalid task accepted")
    print("literal cases",len(queries),flush=True)


def calculate(cases,exact,powers,independent):
    output=StringIO()
    writer=csv.writer(output,lineterminator="\n")
    writer.writerow(["case","radius","weights","capacity","cells","dyadic","paths","exact",
                     "slots","sides",*LABELS,"reference_prices","feasible_shapes"])
    groups={}
    for (k,r,labels),a,b,c in zip(cases,exact,powers,independent,strict=True):
        d=len(r["weights"])
        first=list(map(int,a.split()))
        second=list(map(int,b.split()))
        third=c.split()
        density,fee,slots,*side=first[:-6]
        require(density==r["size"] and 1<=fee<=min(labels["dyadic"],labels["path"])
                and len(side)==d and all(v>0 for v in side) and slots==fee*prod(side)<=r["capacity"],
                "invalid integer result "+k)
        require(second[0]==density and second[1]==labels["dyadic"] and
                second[2]==second[1]*prod(second[3:-6])<=r["capacity"] and
                all(v>0 and v&(v-1)==0 for v in second[3:-6]),"wrong binary price "+k)
        require(list(map(int,third[:3+d]))==first[:-6],"disagreement on "+k)
        prices,feasible=map(int,third[3+d:5+d])
        hist=dict(tuple(map(int,row.split(b":"))) for row in third[5+d:])
        require(len(hist)==len(third)-5-d and hist.get(0)==1 and
                all(0<=i<1<<d and x>=1 for i,x in hist.items()) and
                sum(hist.values())==feasible<=prices,"reference totals")
        row=[k,r["n"]," ".join(map(str,r["weights"])),r["capacity"],density,
             labels["dyadic"],labels["path"],fee,slots," ".join(map(str,side)),*first[-6:],prices,feasible]
        writer.writerow(row)
        for group in ("all",r["kind"],r["kind"]+("-shift" if int(k.split("-")[1])>=16 else "-regular")):
            totals=groups.setdefault(group,Counter())
            totals.update(tasks=1,entries=fee,dyadic=labels["dyadic"],paths=labels["path"],
                          beats_dyadic=int(fee<labels["dyadic"]),beats_paths=int(fee<labels["path"]),
                          beats_both=int(fee<min(labels["path"],labels["dyadic"])),
                          reference_prices=prices,feasible_shapes=feasible,**dict(zip(LABELS,first[-6:])))
    raw=output.getvalue().encode()
    report=dict(groups=groups,source=STUDY,table=sha256(raw).hexdigest(),
                reference=sha256(b"\n".join(independent)+b"\n").hexdigest())
    return raw,report


def verify(driver,reference,small_only=False):
    solver=driver.resolve()
    oracle=reference.resolve()
    small(solver,oracle)
    if small_only:
        return
    cases=records()
    rows=[r for k,r,c in cases]
    exact=invoke([solver],rows)
    powers=invoke([solver,"--dyadic"],rows)
    independent=invoke([oracle],rows)
    raw,report=calculate(cases,exact,powers,independent)
    require((ROOT/"integer.csv").read_bytes()==raw and (ROOT/"integer-check.json").read_bytes()==
            canonical(report),"published comparison differs")
    print(report["groups"]["all"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--driver",type=Path,required=True)
    p.add_argument("--reference",type=Path,required=True)
    p.add_argument("--small-only",action="store_true")
    verify(**vars(p.parse_args()))
