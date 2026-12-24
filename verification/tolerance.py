"""Reconstruct every row of the two-tolerance table in the manuscript."""
from fractions import Fraction as F
from pathlib import Path
from math import floor,ceil
import argparse
import runpy

source=runpy.run_path(str(Path(__file__).with_name("sensitivity.py")))
check=source["check"]
interval=source["interval"]


def reconstruct(data):
    tests=source["fixed"](data)
    out={}
    for name in ("p32","p16"):
        doc=data[name]["certificate"]
        n,a=doc["width"],doc["upper"]
        C=1<<(a-1)
        table=source["compressed"]["Table"](n,doc["radius"],doc["terms"]-1)
        R,v,_,low,high=source["pair"](table,doc)
        records=[]
        cap=F("1.01" if a==102 else "1.009996")
        def excess(x):
            return interval(x*low-1,x*high-1)
        for i,seq in enumerate(doc["medians"]):
            x=floor(v*C)+i
            for j in seq:
                w=F((n-j)*(C*j+(n-1)*(j-1)*x),j*(j-1))
                cost,_,s,zero=table.price(x,C,w)
                check(abs(s)<=sum(abs(t) for _,_,t in zero),"not a median")
                price=cost/(C*R)
                row=dict(v=x,median=str(w),continuous=excess(price))
                if price<=cap*high:
                    row["adjacent"]=[excess(F(table.price(x,C,y)[0])/(C*R))
                                     for y in (floor(w),ceil(w))]
                    check(all(F(lo,10**12)>cap-1 for lo,hi in row["adjacent"]),"possible integer")
                records.append(row)
                x+=1 if i else -1
        out[str(a-1)]=records
        out[str(a)]=tests[str(cap-1)]
    possible=[z for z in out["101"] if "adjacent" in z]
    check(len(possible)==1 and len(out["120"])==2,"unexpected fiber count")
    check(possible[0]["continuous"][1]<10**10,"no continuous solution")
    check(any(z["v"]==possible[0]["v"]*(1<<19) for z in out["120"]),"different rows")
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=Path("results/compressed/critical-48-1.json"))
    p.add_argument("--out",type=Path)
    opts=p.parse_args()
    doc=reconstruct(source["read"](opts.input))
    if opts.out:
        source["save"](opts.out,doc)
    for depth,r in doc.items():
        print(depth,r,flush=True)
