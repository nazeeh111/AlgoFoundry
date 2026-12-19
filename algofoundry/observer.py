"""Counterexample-guided priority synthesis over degree-two cycle observations."""
from functools import lru_cache
from itertools import combinations,combinations_with_replacement,product
from heapq import heappush,heappop
import json
from pathlib import Path
import time

from .cactus import D,CY,append,options,as_matrix
from .specialize import signatures

ALPHABET=tuple((0,s) for s in signatures())+tuple(
    (1,s) for s in combinations_with_replacement(CY,2))


def language():
    yield "cycle",(),1
    yield "parity",CY,1
    for k in (1,2,3):
        for values in combinations(CY,k):
            for target in (0,1,2):
                yield "count", values, target


def observe(spec,degrees):
    name,mask,want=spec
    if name=="cycle":
        return 1
    x=sum(d in mask for d in degrees)
    return int((x%2 if name=="parity" else min(x,2))==want)


def increment(spec,x,d):
    if spec[0]=="cycle":
        return 1
    x+=int(d in spec[1])
    return x%2 if spec[0]=="parity" else min(x,2)


def update(dest,key,cost,tree):
    if key not in dest or dest[key][0]>cost:
        dest[key]=(cost,tree)
        return True
    return False


def combine(degree,slots,values):
    for neighbors,penalty,blocks in options(slots):
        keys=[(degree,a) for a in blocks]
        if all(k in values for k in keys):
            yield (neighbors,penalty,1+sum(values[k][0] for k in keys),
                   tuple(values[k][1] for k in keys))


def complete_cycles(allowed,values,spec):
    # A candidate cycle guesses its bit. At closure the exact count or
    # parity must agree. Interior vertices each see two cycle neighbors.
    moves={}
    for d in CY:
        for extra,pen,n,decor in combine(d,d-2,values):
            for left,right in product(CY,repeat=2):
                sig=tuple(sorted(extra+(left,right)))
                for flag in (0,1):
                    if (flag if d==2 else 0,sig) in allowed:
                        update(moves,(flag,left,d,right,1-pen),n,decor)
    options_by_state={}
    for (flag,left,d,right,w),(n,decor) in moves.items():
        options_by_state.setdefault((flag,left,d),[]).append((right,w,n,decor))
    result={}
    for p,first,flag in product(CY,CY,(0,1)):
        if spec[0]=="cycle" and not flag:
            continue
        start=(p,first,(),increment(spec,0,p))
        seen={start:(0,())}
        queue=[(0,start)]
        while queue:
            length,state=heappop(queue)
            if seen[state][0]!=length:
                continue
            seq=seen[state][1]
            prev,d,M,agg=state
            val=increment(spec,agg,d)
            for nxt,w,n,decor in options_by_state.get((flag,prev,d),()):
                T=append(M,w)
                cost=length+n
                ext=seq+(decor,)
                if nxt==p and M and flag==int(val==spec[2]):
                    label=(tuple(sorted((first,d))),-T[3])
                    update(result,(p,label,flag if p==2 else 0),cost,ext)
                successor=(d,nxt,T,val)
                if update(seen,successor,cost,ext):
                    heappush(queue,(cost,successor))
    return result


def bad_roots(allowed,spec):
    """Return minimum-order bad graphs using only allowed signatures."""
    values={}
    while True:
        changed=False
        more=values.copy()
        for d in D:
            for extra,k,n,t in combine(d,d-1,values):
                for p in D:
                    sig=(0,tuple(sorted(extra+(p,))))
                    if sig in allowed:
                        changed|=update(more,(p,((d,),int(k==0))),n,(t,))
        cy=complete_cycles(allowed,values,spec)
        for (p,block,flag),(n,t) in cy.items():
            if p!=2:
                changed|=update(more,(p,block),n,t)
        if not changed:
            break
        values=more
    failures={}
    # The only degree-two root on a cycle has exactly one cycle block.
    for (p,(neighbors,k),b),(n,t) in cy.items():
        if p==2 and k>=2 and (b,neighbors) in allowed:
            update(failures,(b,neighbors),n+1,(t,))
    for d in CY:
        for sig,k,n,t in combine(d,d,values):
            if k>=2 and (0,sig) in allowed:
                update(failures,(0,sig),n,t)
    return failures


def synthesize(spec):
    remaining=set(ALPHABET)
    layers=[]
    while remaining:
        bad=bad_roots(remaining,spec)
        safe=remaining-set(bad)
        if not safe:
            return {"feature":spec,"layers":layers,
                    "core":[[sig,bad[sig][1]] for sig in sorted(bad)]}
        layers.append(sorted(safe))
        remaining-=safe
    return {"feature":spec,"layers":layers,"core":[]}


def run(dst):
    dst.mkdir(parents=True,exist_ok=True)
    for i,spec in enumerate(language()):
        start=time.process_time()
        result=synthesize(spec)
        print(i,spec,[len(g) for g in result["layers"]],len(result["core"]),
              round(time.process_time()-start,4),flush=True)
        (dst/f"{i:02}.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
        if not result["core"]:
            break


if __name__=="__main__":
    run(Path("results/observers"))
