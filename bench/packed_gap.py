"""Make each pair use its own label on the same h+1 distraction tasks.

Build the explicit failure-contingent policy table, then let an independent
consumer see only the planned attempts and the retained observations.
"""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
import json

from algofoundry.panel import Panel
from algofoundry.closure import require


def stress(h):
    require(h>=8,"budget must be at least eight")
    winner=[["pass"] for _ in range(2+h+1)]+[["miss","pass"] for _ in range(h-1)]
    paths=[winner]
    for j in range(2*h):
        main=[[j,*range(2*h,3*h-1)] for _ in range(2)]
        distractions=[[j//2,"pass"] for _ in range(h+1)]
        paths.append(main+distractions+[["pass"] for _ in range(h-1)])
    known={((i,label),label=="pass") for runs in paths for i,row in enumerate(runs) for label in row}
    return dict(paths=paths,observations=sorted(known,key=lambda e:(e[0][0],str(e[0][1]))))


def run(lengths):
    results=[]
    costs=[]
    for h in lengths:
        doc=stress(h)
        builder=Panel(doc["paths"])
        answer=dict(budget=h,tasks=builder.n,labels=len(builder.code),policies=len(doc["paths"]))
        times=dict(budget=h)
        for method,single in (("joint",False),("individual",True)):
            cpu,wall=process_time(),perf_counter()
            log=builder.compress(doc["observations"],single=single)
            times[method]=dict(cpu=process_time()-cpu,wall=perf_counter()-wall)
            public=Panel(doc["paths"])
            audit=public.audit(log["retained"])
            require(audit==log["audit"] and len(audit)==2*h+3 and
                    all(z["winners"]==[0] and z["loss"]==h-1-int(j>=h+4)
                        for j,z in enumerate(audit)),"independent readback")
            require(log["mandatory"]==3*h+1 and log["extra"]==(
                    h*(h+1) if single else 6*h-2),"wrong theoretical counts")
            answer[method]=dict(mandatory=log["mandatory"],extra=log["extra"],total=len(log["retained"]),
                 constraints=log["rows"],depth=log["depth"],rounds=log["greedy"]["rounds"],
                 flows=log["greedy"]["flows"],gain=log["greedy"]["demand"])
        print(h,answer["joint"]["total"],answer["individual"]["total"],flush=True)
        results.append(answer)
        costs.append(times)
    return results,costs


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--lengths",nargs="+",type=int,default=[8,12,16,20,32])
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    results,timing=run(args.lengths)
    for key,values in (("progress",results),("timing",timing)):
        (args.out/(key+".json")).write_text(json.dumps(values,sort_keys=True,separators=(",",":"))+"\n")
