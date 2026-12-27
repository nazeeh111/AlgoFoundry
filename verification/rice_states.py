"""Independent Rice width counter based on clipped finite differences.

No encoder or ranked-summary imports. Enumerate an interval of possible
quotient totals conditional on the differences already read. Stop a word
at the first forced upward move. Retaining the possible quotient at that
boundary also verifies the joint (parameter and cost) count.
"""
from argparse import ArgumentParser
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path
import json


def check(ok,m):
    if not ok:
        raise ValueError(m)


def count(n,b,t):
    check(0<=t<=n and n>=1 and b>=1,"dimensions")
    if t==0:
        return 1,1

    @lru_cache(None)
    def words(j,a,d):
        # [a,d] contains exactly the possible Q_{j+1} for this word.
        if j<0 or a>n:
            return 1,d-a+1
        count_and_rate=number=0
        m=1<<(b-j-1)
        low=max(0,n-(n-t)*m)
        # A clipped low coordinate. Intervals of attainable current
        # totals overlap or touch because t is positive.
        if a<=low:
            end=min(d,low)
            base,extra=words(j-1,2*a,min(low+end,2*end+t))
            number+=base
            count_and_rate+=extra
        # Every interior symbol fixes the difference exactly.
        for r in range(max(a,low+1),min(d+t,n)+1):
            base,extra=words(j-1,r+max(r-t,a),r+min(d,r))
            number+=base
            count_and_rate+=extra
        # At saturation, k=j+1 wins on zero padding. All further
        # coordinates are saturated. Its quotient is observable as cost.
        if d+t>n:
            number+=1
            count_and_rate+=d-max(a,n+1-t)+1
        return number,count_and_rate

    result=words(b-2,0,t)
    words.cache_clear()
    return result


def direct(word,b):
    length=len(word)
    return min((length*(k+1)+sum(x//(2**k) for x in word),k) for k in range(b+1))


def fingerprint(n,b,prefix):
    """Clipped observations, with the zero-suffix cost separately."""
    t=len(prefix)
    r=[]
    for k in range(b-1):
        d=sum((x+(1<<k))//(2<<k) for x in prefix)
        r.append(max(n-((n-t)<<(b-k-1)),min(n+1,d)))
    return tuple(r),direct(tuple(prefix)+(0,)*(n-t),b)[0]


def separator(n,b,t,a,c):
    """Return a suffix proving two fingerprints inequivalent."""
    if a[0]==c[0]:
        check(a[1]!=c[1],"equal fingerprints")
        return (0,)*(n-t)
    j=next(i for i,(x,y) in enumerate(zip(a[0],c[0],strict=True)) if x!=y)
    debt=n+1-max(a[0][j],c[0][j])
    result=[]
    for _ in range(n-t):
        amount=min(debt,1<<(b-1-j))
        result.append((2*amount-1)<<j if amount else 0)
        debt-=amount
    check(debt==0,"insufficient suffix")
    return tuple(result)


def exhaust(n,b):
    """Minimize by full continuation tables, directly evaluating every cost."""
    reach=[]
    alphabet=range(1<<b)
    for t in range(n+1):
        tails=list(combinations_with_replacement(alphabet,n-t))
        prefixes=list(combinations_with_replacement(alphabet,t))
        a,c={},{}
        for head in prefixes:
            signature=fingerprint(n,b,head)
            cost=tuple(direct(head+tail,b) for tail in tails)
            parameter=tuple(k for l,k in cost)
            for table,key,value in ((a,signature[0],parameter),(c,signature,cost)):
                check(table.setdefault(key,value)==value,"signature collision")
        check(len(set(a.values()))==len(a) and len(set(c.values()))==len(c),"nonminimal fingerprint")
        check((len(a),len(c))==count(n,b,t),"enumeration mismatch")
        reach.append((len(a),len(c)))
    return reach


def audit(report):
    n,b=report["samples"],report["bits"]
    ref=[count(n,b,t) for t in range(n+1)]
    for k,column in enumerate(("index","joint")):
        v=[x[k] for x in ref]
        peak=max(v[:n])
        expected=dict(layers=v,terminal=v[n],width=peak,peaks=[i for i in range(n) if v[i]==peak],
                      bits=(peak-1).bit_length())
        check(report[column]==expected,"wrong state claim")
    return (n,b),[max(s) for s in zip(*ref[:-1])]


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("--tiny",action="store_true")
    args=p.parse_args()
    if args.tiny:
        for n,b in ((1,1),(3,1),(2,2),(5,2),(4,3),(3,4)):
            print("full tables",n,b,exhaust(n,b),flush=True)
    print("independent widths",audit(json.loads(args.report.read_bytes())))
