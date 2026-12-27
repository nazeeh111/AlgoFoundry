"""Independent count of reachable joint classes across a zero extension.

Count clipped-observation words using the number of nonpadding slots p
and the number of remaining slots r separately. This avoids using any
of the birth labels, rank tables or codebook tests of the compressor.
"""
from argparse import ArgumentParser
from functools import lru_cache
from itertools import accumulate,combinations_with_replacement
from pathlib import Path
import json
import runpy

v=runpy.run_path(str(Path(__file__).with_name("rice_states.py")))
check=v["check"]


def images(n,b,p,r):
    """Number of outputs of the continuation map, classified by zero-tail cost.

    p variable symbols have already arrived. Consider suffix increments
    available from r more arrivals, and fix the price multiplier to n.
    The last shift b-1 is an explicit terminal action.
    """
    check(0<=p<n and 0<=r<=n,"slot count")
    if not p:
        return 1
    @lru_cache(None)
    def descend(j,lo,hi):
        if j<0 or lo>n:
            return hi-lo+1
        # All possible totals of quotients after dropping one extra bit
        # are the interval [lo,hi]. Read the contribution c+q, where
        # c is a column count in [0,p] and q is such a total.
        floor=max(0,n-(r<<(b-1-j)))
        result=max(0,hi-max(lo,n+1-p)+1)
        if lo<=floor:
            last=min(floor,hi)
            result+=descend(j-1,2*lo,last+min(floor,p+last))
        for value in range(max(lo,floor+1),min(n,p+hi)+1):
            result+=descend(j-1,value+max(lo,value-p),value+min(hi,value))
        return result
    k=descend(b-2,0,p)
    descend.cache_clear()
    return k


def brute(n,b):
    """Treat a prefix as a complete table indexed by suffix multisets."""
    alphabet=range(1<<b)
    words=[list(combinations_with_replacement(alphabet,i)) for i in range(n+1)]
    widths,inc=[],[]
    for t in range(n):
        labels={prefix:tuple(v["direct"](prefix+tail,b) for tail in words[n-t])
                for prefix in words[t]}
        signatures=set(labels.values())
        old={sig for prefix,sig in labels.items() if prefix and not prefix[0]}
        widths.append(len(signatures))
        inc.append(len(signatures-old))
        check(len(signatures)==images(n,b,t,n-t),"direct state count")
        if t:
            check(len(old)==images(n,b,t-1,n-t),"zero extension count")
    return widths,inc


def verify(data):
    n,b=data["n"],data["b"]
    width,arrival=[],[]
    for t in range(n):
        total=images(n,b,t,n-t)
        width.append(total)
        arrival.append(total-(images(n,b,t-1,n-t) if t else 0))
    check(data["widths"]==width and data["new"]==arrival,"birth table")
    check(sum(arrival)==data["unrefreshed"] and (sum(arrival)-1).bit_length()==data["sparse_bits"],
          "number of no-op states")
    cap=1<<(max(width)-1).bit_length()
    check(data["cap"]==cap and 1<<data["bits"]==cap,"storage budget")
    # Independently minimize the number of phases by checking every
    # possible preceding boundary. Entries are lengths of shortest paths.
    distance=[0]
    def cost(a,b):
        return width[a]+sum(arrival[a+1:b])
    for z in range(1,n+1):
        distance.append(min(1+distance[a] for a in range(z) if cost(a,z)<=cap))
    starts=data["greedy"]
    check(starts[0]==0 and len(starts)==distance[n] and
          all(a<z and cost(a,z)<=cap for a,z in zip(starts,starts[1:]+[n],strict=True)),
          "nonoptimal phase count")
    values=[max(cost(0,i),cost(i,n)) for i in range(1,n)]
    valid=[i for i,size in enumerate(values,1) if size<=cap]
    check(data["one_reset"]==values and data["feasible"]==valid,"one-refresh criterion")
    return dict(peak=max(width),unchanged=sum(arrival),refreshes=distance[n]-1,
                positions=valid,best=min(values) if values else None)


def physical(report,record):
    """Independent sizes of the two position-shared native tables."""
    n,b=report["n"],report["b"]
    lines=record.splitlines()
    check(lines[0]=="bytes 9512" and lines[-1]=="OK","incomplete native run")
    capacities={}
    for k,s in enumerate(report["feasible"]):
        a=images(n,b,s-1,n)
        c=images(n,b,n-1,n-s)
        check([s,a,c]==list(map(int,lines[2*k+1].split())) and max(a,c)<=report["cap"],
              "invalid phase table")
        check(lines[2*k+2]=="streams 20000","stress count")
        capacities[str(s)]=[a,c]
    check(len(lines)==2+2*len(capacities),"extra native groups")
    return capacities


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("--native",type=Path)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    for x,y in ((1,1),(4,1),(2,2),(5,2),(6,3),(3,4)):
        print(x,y,brute(x,y),flush=True)
    report=json.loads(args.report.read_bytes())
    result=verify(report)
    print(result,flush=True)
    if args.native:
        result["tables"]=physical(report,args.native.read_text())
        print(result["tables"])
    if args.output:
        with args.output.open("xb") as f:
            f.write((json.dumps(result,separators=(",",":"),sort_keys=True)+"\n").encode())
