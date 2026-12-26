"""A first-success audit on which individual-label greedy needs quadratically many additions."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from pathlib import Path
import json

from algofoundry.closure import cover,require


def chains(h):
    """Project away mandatory winner paths. Record all deletion constraints.

    Tasks 0,1 each provide one private first failure for each rival followed
    by h-1 shared tail failures. Each pair of rivals also shares h+1 distinct
    one-failure tasks. The winner alone fails on h-1 further tasks.
    """
    require(h>=2,"length")
    count=2+h*(h+1)+h-1
    tail=[tuple(frozenset(range(2*h,2*h+k)) for k in range(h)) for _ in (0,1)]
    rows=[]
    for r in range(2*h):
        private={i:tuple(frozenset({i*3*h+k for k in z|{r}}) for z in tail[i]) for i in (0,1)}
        for j in range(h+1):
            task=2+(r//2)*(h+1)+j
            private[task]=(frozenset([6*h+task]),)
        for omit in range(-1,count):
            cost=h-int(omit>=count-h+1)
            rows.append((cost,{i:v for i,v in private.items() if i!=omit}))
    return rows


def run(lengths):
    records=[]
    timing=[]
    for h in lengths:
        stamp=(perf_counter(),process_time())
        rows=chains(h)
        data=dict(budget=h,tasks=2+h*(h+1)+h-1,rivals=2*h,constraints=len(rows))
        clocks=dict(budget=h,setup_cpu=process_time()-stamp[1],setup_wall=perf_counter()-stamp[0])
        for key,single in (("joint",False),("individual",True)):
            stamp=(perf_counter(),process_time())
            paid,info=cover(rows,single=single)
            clocks[key]=dict(cpu=process_time()-stamp[1],wall=perf_counter()-stamp[0])
            data[key]=dict(added=len(paid),**info)
            require(all(sum(group<=paid for seq in parts.values() for group in seq)>=b
                        for b,parts in rows),"coverage")
            if h>=8:
                require(len(paid)==(h*(h+1) if single else 6*h-2),"theoretical prediction")
        records.append(data)
        timing.append(clocks)
        print(h,len(rows),data["individual"]["added"],data["joint"]["added"],flush=True)
    return records,timing


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--lengths",type=int,nargs="+",default=[8,12,16,20])
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    results,costs=run(args.lengths)
    for key,values in (("progress",results),("timing",costs)):
        (args.out/(key+".json")).write_text(json.dumps(values,sort_keys=True,separators=(",",":"))+"\n")
