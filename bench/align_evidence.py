"""Compare every relevant prefix to exact arithmetic. Never price a terminal row."""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path

from algofoundry.scan_search import read,save
from algofoundry.train_correction import prepare
from algofoundry.two_attempts import require
from verification.five import Restricted


def run(inputs,retained):
    archive=read(retained)
    source=read(inputs)
    diff=[]
    total=0
    for t,r in zip(source,archive,strict=True):
        require(t["spec"]==r["geometry"]["spec"] and t["bits"]==r["geometry"]["bits"]
                and t["key"]==r["task"],"wrong input")
        task=prepare(t)
        exact=Restricted(dict(geometry=r["geometry"],observed=[]))
        exact.sealed=True
        for h in range(task.h):
            for path in product(range(2),repeat=h):
                a=task.split(path).features
                b=exact.expand(path)[0]
                total+=1
                for j in (5,9,18):
                    if a[j]!=b[j]:
                        diff.append(dict(key=t["key"],path="".join(map(str,path)),coordinate=j,
                                         floating=a[j],rational=b[j]))
        require(not task.submissions and not exact.seen,"terminal submission")
    return dict(cases=len(archive),prefixes=total,labels=0,coordinates=[5,9,18],differences=diff)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=Path("results/correction-inputs.json"))
    p.add_argument("--retained",type=Path,default=Path("results/minimum-log/retained.json"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    summary=run(args.inputs,args.retained)
    save(args.out,summary)
    print(summary["prefixes"],"prefixes",len(summary["differences"]),"differences")
