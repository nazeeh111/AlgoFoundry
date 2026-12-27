"""Compare the full optimizer sets from two independent searches."""
from argparse import ArgumentParser
from pathlib import Path
import json
import math

W=(1,1,2,4,8,16,32,64)


def check(ok,message):
    if not ok:
        raise ValueError(message)


def confirm(rows,record):
    native=iter(record.splitlines())
    check(set(rows)=={"19","20"},"bits")
    for k in ("19","20"):
        doc=rows[k]
        b,nodes,complete,opt,dyadic,bytes_=map(int,next(native).split())
        check(b==int(k)==doc["bits"] and doc["capacity"]==64 and tuple(doc["weights"])==W,"task")
        check(nodes>=complete==doc["trials"]["complete"],"different feasible count")
        check(doc["minimum"]==opt and doc["table_bytes"]==bytes_,"optimum")
        levels=doc["powers"]
        check(levels[-1]["slots"]>1<<b and levels[-2]["entries"]==dyadic and
              levels[-2]["slots"]<=1<<b,"dyadic budget")
        for i,row in enumerate(levels):
            r=row["radices"]
            check(math.prod(r)==1<<i and row["slots"]==row["entries"]*(1<<i),"dyadic costs")
            if i:
                old=levels[i-1]["radices"]
                j=next(j for j in range(8) if old[j]!=r[j])
                check(old[j]*W[j]==min(x*y for x,y in zip(W,old,strict=True)) and
                      r==[x*(1+int(a==j)) for a,x in enumerate(old)],"dyadic rule")
        minima=set()
        tables=set()
        for _ in doc["winners"]:
            line=next(native)
            check(line.startswith("min "),"expected minimum")
            p=tuple(map(int,line.split()[1:]))
            check(len(p)==8 and p not in minima,"minima")
            minima.add(p)
        check(len(doc["winners"])==len(minima) and set(map(tuple,doc["winners"]))==minima,
              "all minimizing radices")
        for _ in doc["designs"]:
            line=next(native)
            check(line.startswith("table "),"expected table")
            p=tuple(map(int,line.split()[1:]))
            check(len(p)==11 and p not in tables,"table optima")
            tables.add(p)
        expected=set()
        for d in doc["designs"]:
            p=tuple(d["radices"])
            check(d["slots"]==math.prod(p)*d["entries"]<=1<<b,"physical IDs")
            check(8*d["entries"]+(2 if d["entries"]<=65536 else 4)*(d["left"]+d["right"])==bytes_,
                  "table size")
            expected.add(p+(d["mask"],d["left"],d["right"]))
        check(tables and tables==expected and len(tables)==len(doc["designs"]),"all table winners")
        print("budget",b,"reversed search",nodes,"feasible",complete,
              "entries",opt,"dyadic",dyadic,"table bytes",bytes_,"ties",len(tables))
    check(next(native)=="OK" and list(native)==[],"native run incomplete")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("reference",type=Path)
    args=p.parse_args()
    confirm(json.loads(args.report.read_bytes()),args.reference.read_text())
