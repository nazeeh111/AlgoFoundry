"""Post hoc limits on all nonnegative mixtures of three-input shock sizes.

Allow a fresh mixture at *each* prefix, including knowledge of the best
continuation. The arithmetic here is rational on the recorded seven-place
inputs. A forced choice with insufficient margin in this relaxation cannot
be made by the exact score rule even after changing its number of atoms.
"""
from collections import Counter
from itertools import combinations
from pathlib import Path
from time import process_time,monotonic
import argparse
import runpy
import numpy as np

reader=runpy.run_path(str(Path(__file__).with_name("marginal_panel.py")))
read,save,check=(reader[k] for k in ("read","save","check"))
SCALE=10_000_000
AXES=((1,0,0,0),(0,1,0,0),(0,0,1,0))
ACTORS=tuple(f"learn-{s}-101" for s in (0,96,192,288))+(
    "ridge-0.01","inverse","first-1","distance","phase-0.75","memory")


def rows(z):
    """Return the base cost and one rational hinge per observed site."""
    a=np.rint(z*SCALE)
    check(np.max(a)<2**52 and np.all(a>=0) and np.max(abs(z-a/SCALE))<1.e-10,
          "rounding observation")
    return sum(int(x) for x in a[:,1]),[tuple(int(v) for v in (u,p,f,x))
            for x,g,u,p,f in a if u+p+f>0]


def intersection(a,b,c):
    """Meet of three independent planes in the nonnegative octant."""
    x,y,z,t=a
    u,v,w,r=b
    p,q,h,s=c
    D=x*(v*h-w*q)-y*(u*h-w*p)+z*(u*q-v*p)
    if not D:
        return None
    i=t*(v*h-w*q)-y*(r*h-w*s)+z*(r*q-v*s)
    j=x*(r*h-w*s)-t*(u*h-w*p)+z*(u*s-r*p)
    k=x*(v*s-r*q)-y*(u*s-r*p)+t*(u*q-v*p)
    if D<0:
        i,j,k,D=-i,-j,-k,-D
    return (i,j,k,D) if min(i,j,k)>=0 else None


def value(terms,x):
    i,j,k,d=x
    return sum(max(0,u*i+p*j+f*k-l*d) for u,p,f,l in terms)


def possible(a,b,wanted,stats):
    """Is score(a)-score(b) strictly above +5, or at least -5?

    Use integers in units 1e-7. Halfway at positive 5 rounds to zero
    under ties-to-even, so a far decision requires strict inequality.
    Negate the order of the arguments when testing a near decision.
    """
    left,A=a
    right,B=b
    offset=left-right-(5 if wanted else -5)
    stats["tested"]+=1
    if offset>0 or (not wanted and not offset):
        stats["zero"]+=1
        return True
    for j in range(3):
        if sum(r[j] for r in A)>sum(r[j] for r in B):
            stats["unbounded"]+=1
            return True
    # A finite convex maximum on each B region is attained at a vertex.
    # Axes are first, making one-dimensional witnesses inexpensive.
    planes=list(dict.fromkeys([*AXES,*B]))
    for a,b,c in combinations(planes,3):
        stats["triples"]+=1
        x=intersection(a,b,c)
        if not x:
            continue
        stats["vertices"]+=1
        above=offset*x[-1]+value(A,x)-value(B,x)
        if above>0 or (not wanted and not above):
            stats["vertex"]+=1
            return True
    stats["excluded"]+=1
    return False


def allowed(x,stats):
    a,b=map(rows,x)
    return [possible(b,a,False,stats),possible(a,b,True,stats)]


def trace(p):
    return "".join(map(str,p))


def analyze(d,stats):
    proof=d["reference"]["proof"]
    check(d["reference"]["status"]=="success" and proof is not None,"expected frozen complete panel")
    obs,leaves=reader["expand"](proof,reader["start"](proof))
    good=[k for k,v in leaves.items() if v[-1]]
    active={k[:j] for k in good for j in range(len(k)+1)}
    decisions={}
    def decision(k):
        if k not in decisions:
            decisions[k]=allowed(obs[k][0],stats)
        return decisions[k]
    def permitted(path):
        return all(decision(path[:j])[a] for j,a in enumerate(path))
    successful=[k for k in good if permitted(k)]
    events={}
    for actor in ACTORS:
        row=d["actors"][actor]
        path=tuple(row["choices"])
        check(row["success"]==(path in good),"changed outcome")
        if good and path not in good:
            j=next(j for j in range(len(path)) if path[:j+1] not in active)
            before=path[:j]
            # Unique action that keeps some successful leaf viable.
            desired=1-path[j]
            events[actor]=dict(prefix=trace(before),lost_at=j+1,remaining=len(path)-j,
                 needed=desired,available=decision(before)[desired])
    return dict(paths=len(leaves),good=len(good),feasible=len(successful),
                successes=[trace(k) for k in good],
                impossible={trace(k):v for k,v in sorted(decisions.items()) if not all(v)},
                losses=events)


def run(panel,out,cost=None):
    t=process_time(),monotonic()
    meta=read(panel/"inputs.json")
    check(not meta["fixture"] and len(meta["cases"])==180,"wrong panel")
    records={}
    stats=Counter()
    for i,key in enumerate(meta["cases"],1):
        records[key]=analyze(read(panel/(key+".json")),stats)
        if i%30==0:
            print(i,dict(stats),flush=True)
    groups={}
    for family in ("cycle","surface"):
        cases=[r for k,r in records.items() if k.startswith(family+"-")]
        actors={}
        for actor in ACTORS:
            losses=[r["losses"][actor] for r in cases if actor in r["losses"]]
            actors[actor]=dict(lost=len(losses),by_step=dict(Counter(r["lost_at"] for r in losses)),
                        by_remaining=dict(Counter(r["remaining"] for r in losses)),
                        obstructed=sum(not r["available"] for r in losses))
        group=dict(actors=actors,reachable=sum(r["good"]>0 for r in cases),
                   feasible=sum(r["feasible"]>0 for r in cases),
                   valid_paths=sum(r["good"] for r in cases),
                   feasible_paths=sum(r["feasible"] for r in cases))
        groups[family]=group
        print(family,group["reachable"],group["feasible"],actors["learn-288-101"])
    save(out,dict(seed=meta["seed"],work=dict(stats),families=groups,records=records))
    if cost:
        save(cost,dict(cpu=process_time()-t[0],wall=monotonic()-t[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--panel",type=Path,default=Path("results/marginal-panel"))
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cost",type=Path)
    run(**vars(p.parse_args()))
