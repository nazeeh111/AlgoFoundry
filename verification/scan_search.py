"""Verify the normalized search outcomes independently of the native engine.

The census uses Python and NumPy. It never executes the learned program or
the optimizer. For the unrestricted inverse use the finite-difference proof
to recompute every width's optimum, including the lexicographic tie break.
"""
from pathlib import Path
from hashlib import sha256
from math import comb,gcd,lcm
import argparse
import json

FREEZE="95294edfedfdf6d86d2a47b2583c1113f859abc7"
BUDGET=960799
CUTS=(1,10,100,1000,10000,100000,BUDGET)


def check(ok,what):
    if not ok:
        raise ValueError(what)


def read(path):
    return json.loads(Path(path).read_bytes())


def signed(xs):
    d=gcd(*xs)
    check(d,"zero direction")
    if next(x for x in xs if x)<0:
        d=-d
    return [x//d for x in xs]


def normalize(xs,k):
    v=signed(xs)
    r=len(v)-1
    check(all(sum(x*comb(i,j) for i,x in enumerate(v))==0 for j in range(k)) and
          sum(x*comb(i,k) for i,x in enumerate(v))!=0,"wrong first differing subset count")
    scale=lcm(*(r//gcd(r,j*x) for j,x in enumerate(v)))
    rows=[[max(0,d*x*scale) for x in v] for d in (-1,1)]
    mass=sum(rows[0])
    diff=sum(j*n for j,n in enumerate(rows[0]))*2-mass*r
    check(diff%r==0 and mass==sum(rows[1]),"impossible balance")
    pad=diff//r
    for row in rows:
        row[-1 if pad<0 else 0]+=abs(pad)
        check(all(j*x%r==0 for j,x in enumerate(row)) and
              2*sum(j*x for j,x in enumerate(row))==r*sum(row),"degree imbalance")
    return dict(primitive=v,r=r,scale=scale,delta=pad,cost=sum(map(sum,rows))+2*r)


def reconstructed(record,method,k):
    q=record["proposal"]
    if method=="direct":
        return q
    if method=="step-1":
        return [0]*k+[(-1)**k*x for x in q]
    if method=="steps":
        v=[1]
        for step in q:
            v=[x-y for x,y in zip(v+[0]*step,[0]*step+v)]
        return v
    for _ in range(k):
        if method=="saturated":
            check(max(map(abs,q))<4,"saturation ignored")
        q=[x-y for x,y in zip(q+[0],[0]+q)]
    return q


def score(z):
    return z["cost"],z["r"],z["primitive"]


def verify_method(section,method,k):
    check(section["k"]==k,"wrong order")
    total=section["work"]
    if method!="steps":
        check(total["attempts"]==BUDGET and len(section["checkpoints"])==len(CUTS),"wrong matched budget")
    check(len(section["costs"])==len(section["by_width"])==7,"width coverage")
    for field,value in total.items():
        check(value==sum(x[field] for x in section["costs"]),"accounting")
    for i,(counts,winner) in enumerate(zip(section["costs"],section["by_width"])):
        if method!="steps":
            check(counts["attempts"]==7**(i+1),"width budget")
        check(counts["attempts"]>=counts["produced"]>=counts["valid"]>=0,"candidate counts")
        check((winner is not None)==bool(counts["valid"]),"missing winner")
        if winner is not None:
            check(winner["r"]==k+i,"wrong span")
    items=section["improvements"]
    for u,v in zip(items,items[1:]):
        check(score(v)<score(u) and u["trial"]<v["trial"],"non-improvement")
    for x in items+section["by_width"]:
        if x is not None:
            val=normalize(reconstructed(x,method,k),k)
            check(all(x[key]==v for key,v in val.items()),"wrong realized proposal")
    for j,z in enumerate(section["checkpoints"]):
        seen=[entry for entry in items if entry["trial"]<=CUTS[j]]
        check((seen[-1] if seen else None)==z,"wrong cutoff")
    winners=[w for w in section["by_width"] if w]
    check(section["best"]==(min(winners,key=score) if winners else None)==(items[-1] if items else None),
          "inconsistent best")
    return section["best"]


def direct_census(k,n):
    """Exactly check half the signed latent cube, with paired negatives.

    A nonzero terminal sum is necessary and sufficient. Clearing gcd
    in the input is equivalent to clearing it in the output since the
    integer triangular change of basis has a unit diagonal.
    """
    import numpy as np
    r=n+k-1
    valid=0
    minimum=None
    winner=None
    radix=7**np.arange(n-1,-1,-1,dtype=np.int64)
    cols=np.arange(r+1)
    # The other half of the cube has the opposite signs in every bin.
    stop=(7**n-1)//2
    for start in range(0,stop,8192):
        numbers=np.arange(start,min(start+8192,stop),dtype=np.int64)
        q=(numbers[:,None]//radix[None,:])%7-3
        mask=np.sum(q,axis=1)!=0
        q=q[mask]
        valid+=2*len(q)
        if len(q)==0:
            continue
        q=-q//np.gcd.reduce(q,axis=1)[:,None]
        # The repeated difference is independent of native enumeration.
        v=np.diff(np.pad(q,((0,0),(k,k))),n=k,axis=1)
        # np.diff on a left padded sequence starts with the first input.
        weight=np.abs(v)
        factor=r//np.gcd(np.gcd.reduce(weight*cols,axis=1),r)
        size=weight.sum(axis=1)*factor
        pad=np.abs((weight*cols).sum(axis=1)*factor//r-size//2)
        cost=2*r+size+2*pad
        c=int(np.min(cost))
        if minimum is not None and c>minimum:
            continue
        choices=v[cost==c]
        qmin=choices[np.lexsort(choices.T[::-1])[0]].tolist()
        if minimum is None or c<minimum or qmin<winner:
            minimum,winner=c,qmin
    return valid,minimum,winner


def verify(root,partial=False,light=False):
    info=read(root/"inputs.json")
    check(info["seed"]==FREEZE and info["budget"]==list(CUTS),"seed or checkpoints changed")
    for filename,digest in info["files"].items():
        check(sha256(Path(filename).read_bytes()).hexdigest()==digest,"changed frozen file "+filename)
    compare=read(root/"summary.json") if not partial else None
    plan=info["routes"]
    check(len(plan)==13 and plan["unlimited"]==plan["guards-removed"]==plan["step-4"]==plan["step-5"],
          "sharing of identical fits")
    for k in range(2,15):
        names=sorted(set(plan.values()))
        files={name:root/f"{k:02}-{name}.json" for name in names}
        if partial and not all(f.is_file() for f in files.values()):
            continue
        records={name:read(f) for name,f in files.items()}
        best={name:verify_method(entry,name,k) for name,entry in records.items()}
        exact=records["analytic"]
        check(exact==dict(records["step-4"],method="analytic"),"learned and analytic paths differ")
        if not light:
            for n in range(1,8):
                valid,cost,signal=direct_census(k,n)
                optimum=exact["by_width"][n-1]
                check(valid==exact["costs"][n-1]["valid"] and signal==optimum["primitive"] and
                      cost==optimum["cost"],f"independent census {k}, {n}")
        if compare:
            expected={name:best[arm] for name,arm in plan.items()}
            expected["impulse"]=dict(normalize([(-1)**j*comb(k,j) for j in range(k+1)],k),
                                     proposal=[1],trial=1)
            check(compare[str(k)]==expected,"summary")
        print(k,"verified",exact["best"]["cost"],best["adaptive"]["cost"],flush=True)
    if compare:
        check(set(compare)=={str(k) for k in range(2,15)},"panel composition")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results/scan-search"))
    p.add_argument("--partial",action="store_true")
    p.add_argument("--light",action="store_true")
    args=p.parse_args()
    verify(args.root,args.partial,args.light)
