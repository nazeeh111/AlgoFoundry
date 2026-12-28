"""Rotate native variants and check every returned side vector before reporting times."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
from statistics import median
from subprocess import run
from time import monotonic_ns

V=runpy.run_path(str(Path(__file__).resolve().parents[1]/"verification/mixed_tiles.py"))
MODES=["default","separate","ascending","untrimmed","dyadic"]


def time_variants(driver,rounds):
    cases=V["records"]()
    feed=V["physical"]([r for k,r,c in cases])
    records=[]
    expected=None
    stats={}
    for i in range(rounds):
        for mode in MODES[i%len(MODES):]+MODES[:i%len(MODES)]:
            cmd=[str(driver.resolve()),"--time"]
            if mode!="default":cmd.append("--"+mode)
            start=monotonic_ns()
            call=run(cmd,input=feed,stdout=-1,stderr=-1,check=True)
            elapsed=monotonic_ns()-start
            count,ticks,rate=map(int,call.stderr.split())
            V["require"](count==len(cases) and ticks>0 and rate>0,"wrong clock")
            answers=[]
            visits=[0]*6
            for line,(_,shape,old) in zip(call.stdout.splitlines(),cases,strict=True):
                q=list(map(int,line.split()))
                if mode=="dyadic":
                    V["require"](q[1]==old["dyadic"],"different binary optimum")
                answers.append(q[:-6])
                visits=[x+y for x,y in zip(visits,q[-6:],strict=True)]
            if expected is None:expected=answers
            V["require"](mode=="dyadic" or expected==answers,"different optimum or tie")
            V["require"](stats.setdefault(mode,visits)==visits,"changed counters")
            records.append(dict(round=i,mode=mode,ticks=ticks,rate=rate,elapsed_ns=elapsed))
            print(i,mode,ticks,rate,elapsed,flush=True)
    return dict(cases=len(cases),records=records,counters={k:dict(zip(V["LABELS"],v,strict=True))
               for k,v in stats.items()},source=V["STUDY"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--driver",type=Path,required=True)
    p.add_argument("--rounds",type=int,default=5)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    V["require"](a.rounds>0 and not a.out.exists(),"provide a new destination")
    result=time_variants(a.driver,a.rounds)
    with a.out.open("xb") as f:f.write(V["canonical"](result))
    for variant in MODES:
        rows=[q for q in result["records"] if q["mode"]==variant]
        print(variant,median(q["ticks"]/q["rate"] for q in rows),result["counters"][variant])
