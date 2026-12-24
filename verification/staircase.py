"""Certify the complete set of least depths in an interval of allowed noise.

A separate signed calculation at depth 120 excludes every first-coordinate
row but one, even at the loosest budget. Convexity and the two immediate
integer neighbors suffice to certify minima at every intervening depth.
"""
from fractions import Fraction as F
from math import floor,ceil
from pathlib import Path
from time import process_time,perf_counter
import argparse
import runpy

source=runpy.run_path(str(Path(__file__).with_name("sensitivity.py")))
check=source["check"]
SCALE=10**22
LOWER=9996*10**16
UPPER=10**20
WIDTH=281474976713251


def percent(units):
    return (str(units//UPPER)+"."+str(units%UPPER).zfill(20)).rstrip("0").rstrip(".")


def representative(lower,upper):
    for n in reversed(range(21)):
        unit=10**n
        point=(lower+unit-1)//unit*unit
        if point<=upper:
            return point
    raise ValueError("no representable test value")


def verify(data):
    n=data["width"]
    check(type(n) is int and n==WIDTH and data["precision"]==72,"fixed problem")
    K,J=data["radius"],data["terms"]-1
    check(type(K) is int and type(J) is int and 0<J<16*81,"truncation")
    table=source["compressed"]["Table"](n,K,J)
    R,v0,w0,lo,hi=source["pair"](table,data)
    v=data["v"]
    second=data["second"]
    medians=data["medians"]
    later=data["later"]
    check(len(second)==20 and len(medians)==3 and len(later)==2 and
          all(type(t) is int for t in [v,*second,*later,*medians]),"coordinates")

    def bounds(a,x,y):
        val,_,s,zeros=table.price(x,1<<a,y)
        ratio=F(val)/((1<<a)*R)
        return [floor((lo*ratio-1)*SCALE),ceil((hi*ratio-1)*SCALE)],abs(s)<=sum(
                       abs(d) for _,_,d in zeros)

    start=v<<19
    continuous=[]
    for t,j in enumerate(medians):
        x=start+t-1
        check(max(table.lo,2)<=j<=table.hi,"position")
        y=(n-j)*(F(1<<120,j-1)+F((n-1)*x,j))
        r,is_median=bounds(120,x,y)
        check(is_median,"profile minimum")
        check(r[1]<UPPER if t==1 else r[0]>UPPER,"one row condition")
        continuous.append(r)

    rows=[]
    stops=[]
    for a,w in enumerate(second,101):
        x=v<<(a-101)
        center=bounds(a,x,w)[0]
        left=bounds(a,x,w-1)[0]
        right=bounds(a,x,w+1)[0]
        check(center[1]<min(left[0],right[0]),"not a certified integer minimum")
        rows.append(dict(depth=a,pair=[x,w],bounds=center,left=left,right=right))
        if a==101:
            check(center[0]>UPPER,"unexpected opportunity earlier")
        elif w!=2*second[a-102]:
            before=rows[-2]["bounds"]
            check(LOWER<center[0]<=center[1]<min(UPPER+1,before[0]),"ambiguous transition")
            point=representative(center[1],min(UPPER,before[0]-1))
            stops.append(dict(depth=a,allowance=percent(point),pair=[x,w],units=point))
        else:
            check(rows[-2]["bounds"]==center,"same normalized formula changed")
    end=bounds(121,*later)[0]
    check(end[1]<LOWER and rows[-1]["bounds"][0]>LOWER,"endpoints")
    stops.append(dict(depth=121,allowance=percent(LOWER),pair=later,units=LOWER))
    return dict(width=n,scale=SCALE,continuous=continuous,levels=rows,upper_witness=end,stops=stops)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=Path("results/staircase.json"))
    p.add_argument("--out",type=Path)
    p.add_argument("--cost",type=Path)
    opts=p.parse_args()
    t=process_time(),perf_counter()
    result=verify(source["read"](opts.input))
    print("continuous",result["continuous"])
    for r in result["stops"]:
        print(r["allowance"]+"%",r["depth"],flush=True)
    if opts.out:
        source["save"](opts.out,result)
    if opts.cost:
        source["save"](opts.cost,dict(cpu=process_time()-t[0],wall=perf_counter()-t[1]))
