"""Independently count complete unclipped shadows using marginal observations.

The last column is an implicit stop. The full states preserve every
earlier clipped-high comparison, together with the padded output cost in
joint mode. This verifier imports neither the stationary codec nor the
arithmetic count. It also generates all index base cases of the proof.
"""
from argparse import ArgumentParser
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path
import json
import runpy

ref=runpy.run_path(str(Path(__file__).with_name("rice_states.py")))
check=ref["check"]


def classify(n,b,p,r):
    """p variable symbols and comparison floors induced by r spare slots.

    For r=n we obtain all untruncated lower comparisons. This is a
    representation count, regardless of simultaneous physical attainability
    of p+r symbols. For r=n-t, p=t and p=t-1 give the layer and zero image.
    """
    if p==0:
        return 1,1

    @lru_cache(None)
    def visit(j,lo,hi):
        if j<0:
            return 1,hi-lo+1
        d=max(0,n-(r<<(b-1-j)))
        # Every distinct clipped observation leads to its own subtree.
        # For saturation only the last quotient contributes to the cost.
        i=c=0
        if hi+p>n:
            i=1
            c=hi-max(lo,n+1-p)+1
        if lo<=d:
            z=min(d,hi)
            a,both=visit(j-1,2*lo,z+min(d,z+p))
            i+=a
            c+=both
        for diff in range(max(lo,d+1),min(n,p+hi)+1):
            a,both=visit(j-1,diff+max(lo,diff-p),diff+min(diff,hi))
            i+=a
            c+=both
        return i,c
    value=visit(b-2,0,p)
    visit.cache_clear()
    return value


def brute(n,b):
    groups=[set(),set()]
    for row in combinations_with_replacement(range(1<<b),n):
        v=tuple(min(n+1,sum((x+(1<<j))//(2<<j) for x in row)) for j in range(b-1))
        groups[0].add(v)
        groups[1].add((v,ref["direct"](row,b)[0]))
    size=tuple(map(len,groups))
    check(classify(n,b,n,n)==size,"independent full count")
    return size


def small_cases():
    # For n=3,5,7 the earlier affine-width theorem applies from
    # 2*bit_length(n)+1. Include the following increment.
    tables={}
    for n in (3,5,7):
        result=[]
        for b in range(4,2*n.bit_length()+3):
            t=(n+1)//2
            i,j=ref["count"](n,b,t)
            check((i,j)==classify(n,b,t,n-t),"layer")
            result.append(2*i-classify(n,b,n,n)[0])
        check(min(result)>=0 and result[-1]>=result[-2],"finite initial cases and slope")
        tables[str(n)]=result
    return tables


def gaps():
    cases=[]
    for n in range(2,14):
        for b in range(2,12):
            actual=classify(n,b,n,n)
            peak=[1,1]
            unchanged=[1,1]
            for t in range(1,n):
                live=classify(n,b,t,n-t)
                zero=classify(n,b,t-1,n-t)
                for mode in (0,1):
                    peak[mode]=max(peak[mode],live[mode])
                    unchanged[mode]+=live[mode]-zero[mode]
            for k,x in enumerate(actual):
                check(peak[k]<=unchanged[k]<=x<=2*peak[k],"one-bit bound")
                if (unchanged[k]-1).bit_length()>(peak[k]-1).bit_length():
                    cases.append([n,b,"joint" if k else "index",peak[k],unchanged[k],x])
    return cases


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("codec",type=Path)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    for a,bits in [(1,1),(1,8),(2,4),(4,3),(7,2)]:
        print("brute",a,bits,brute(a,bits),flush=True)
    bases=small_cases()
    cases=gaps()
    print("base cases",bases,"bit gaps",len(cases),cases[:8],flush=True)
    example=classify(64,16,64,64)
    report=json.loads(args.codec.read_bytes())
    for k,x in zip(("index","joint"),example,strict=True):
        check(report[k]==dict(width=x,bits=(x-1).bit_length()),"codec width")
    receipt=dict(finite=bases,enumerated=cases,stationary=example)
    print("unclocked",example)
    if args.out:
        with args.out.open("xb") as f:
            f.write((json.dumps(receipt,separators=(",",":"),sort_keys=True)+"\n").encode())
