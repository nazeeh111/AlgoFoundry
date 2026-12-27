"""Matched block-selection timings on the pilot residuals and constructed stresses."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
from .air_data import batches
from algofoundry.rice_codec import reduced,errors,LAST
from algofoundry.scan_search import save


def inputs():
    for signal in ("pm25","dewpoint"):
        blocks=[]
        for key,group in batches("pilot"):
            if key.endswith(signal):
                for row in group:
                    _,data=reduced([v for v in row["values"] if v is not None])
                    folded=list(errors(data,LAST))
                    blocks.extend(folded[j:j+64] for j in range(0,len(folded)-63,64))
        yield signal,blocks
    rng=Random(3960417)
    stress=[]
    for j in range(1024):
        k=(j//4)%16
        if j%4==0:
            row=[2<<min(k,14)]*64
        elif j%4==1:
            row=[0]*63+[65535]
        elif j%4==2:
            row=[rng.randrange(65536) for _ in range(64)]
        else:
            row=[(1<<(i//4)) if i%3 else 0 for i in range(64)]
        stress.append(row)
    yield "stress",stress


def run(binary,output,compiler,chunks=False,phase=False,tiles=False,mixed=False):
    text=[]
    for signal,rows in inputs():
        text.append(f"{signal} {len(rows)}")
        for v in rows:
            cost,k=min((64*(i+1)+sum(x//(1<<i) for x in v),i) for i in range(16))
            text.append(" ".join(map(str,[*v,k,cost])))
    payload=("\n".join(text)+"\n").encode()
    cmd=[str(binary.resolve())]+(["mixed"] if mixed else ["tiles"] if tiles else ["phase"] if phase else ["chunks"] if chunks else [])
    trials=subprocess.run(cmd,input=payload,stdout=subprocess.PIPE,check=True)
    first,*rest=trials.stdout.decode().splitlines()
    _,size,cpu,wall=first.split()
    report=dict(payload=sha256(payload).hexdigest(),host=platform.machine(),
                system=platform.system(),compiler=subprocess.check_output(
                    [compiler,"--version"],text=True).splitlines()[0],
                construction=dict(bytes=int(size),cpu=float(cpu),wall=float(wall)),rows=[])
    per_item=defaultdict(lambda:defaultdict(list))
    for line in rest:
        signal,trial,label,loops,n,token,seconds,elapsed=line.split()
        row=dict(suite=signal,rep=int(trial),method=label,passes=int(loops),blocks=int(n),
                 receipt=int(token),cpu=float(seconds),wall=float(elapsed))
        report["rows"].append(row)
        per_item[signal][label].append(1e9*row["cpu"]/(row["blocks"]*row["passes"]))
    totals={s:{method:round(median(t),2) for method,t in v.items()} for s,v in per_item.items()}
    save(output,dict(report,median_ns=totals))
    for key,measure in totals.items():
        print(key,measure,flush=True)


if __name__=="__main__":
    q=ArgumentParser(description=__doc__)
    q.add_argument("--binary",type=Path,required=True)
    q.add_argument("--output",type=Path,required=True)
    q.add_argument("--compiler",default="c++")
    kind=q.add_mutually_exclusive_group()
    kind.add_argument("--chunks",action="store_true")
    kind.add_argument("--phase",action="store_true")
    kind.add_argument("--tiles",action="store_true")
    kind.add_argument("--mixed",action="store_true")
    run(**vars(q.parse_args()))
