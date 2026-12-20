"""Post hoc matched-pair counts for the trained shared-operator class."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse
import numpy as np
from .aggregate import CODES
from .aggregate import shapes,complete,objectives,all_outputs
from .selector import OPERATIONS,UNARIES
from .compress import write


def projection(a,b,f,x0,x1,x2,x3,op):
    branch = sum(UNARIES[f][t]<<(2-i) for i,t in enumerate(OPERATIONS[b]))
    readout = 8*x0+4*x1+2*x2+x3
    return int(np.ravel_multi_index((a,branch,f,readout,op),(2,8,4,16,6)))


def search():
    indices = [projection(*c.tolist()) for c in CODES]
    reports=[]
    witness = None
    for n,form,inner in shapes():
        edges=complete(n,inner)
        answer,_ = all_outputs(n,edges)
        alpha,mandatory = objectives(n,edges)
        shared = answer[:,indices]
        packed = [int.from_bytes(x.tobytes(),"little") for x in np.packbits(shared,axis=1)]
        groups = defaultdict(lambda:[[],[]])
        for i,opt in enumerate(alpha.tolist()):
            groups[i.bit_count(),opt][int(mandatory[i]!=0)].append(i)
        first = None
        count = Counter()
        for (weight,best),(safe,unsafe) in groups.items():
            for a in safe:
                for b in unsafe:
                    survivors = (packed[b]&~packed[a]).bit_count()
                    count[survivors] += 1
                    row = (weight,a,b,best)
                    if survivors==2 and (first is None or row<first):
                        first = row
        if n==4 and form=="chain":
            lo,hi = 25,44
            witness = dict(masks=[lo,hi],forced=[int(mandatory[i]) for i in (lo,hi)],
                           optima=[int(alpha[i]) for i in (lo,hi)],
                           shared=CODES[shared[hi]&~shared[lo]].tolist(),
                           full=int((answer[hi]&~answer[lo]).sum()))
        reports.append(dict(n=n,shape=form,pairs=sum(count.values()),unique=count[2],first=first,
                            histogram={str(k):v for k,v in sorted(count.items())}))
        print(n,form,sum(count.values()),count[2],first,flush=True)
    return dict(witness=witness,panels=reports)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/sharing.json"))
    args=p.parse_args()
    result=search()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    write(args.out,result)
    print(result["witness"])
