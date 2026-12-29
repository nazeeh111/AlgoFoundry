"""Replay learned calibration and enumerate the numerical separation independently.

No discovery, training or compiler imports. The original response-panel verifier
supplies a second matrix generator. The numerical checks additionally evolve
integer site values directly in time and invert them in the space direction.
"""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verification.response_oracle import archive,bases,choice,digest,linear,possible
from verification.response_panel import generate,RULES
from verification.routed import check,pack

ROOT=Path("results/routed")
VALUES=(-2,-1,1,2)


def place(dimension,site,value):
    return tuple(value if k==site else 0 for k in range(dimension))


def reconstruct(signal,medium):
    """Given the boundary column, solve outwards for one new spatial column at a time."""
    previous=[(0,)*len(signal[0])]*len(signal)
    current=signal
    data=[]
    while current:
        data.append(current[0])
        a=medium[(len(data)-1)&1]
        new=[tuple(y-a*x-medium[2]*z for y,x,z in zip(next_v,v,old,strict=True))
             for next_v,v,old in zip(current[1:],current,previous)]
        previous,current=current,new
    return data


def simulate(data,medium):
    layer=data
    states=[]
    while layer:
        states.append(layer[0])
        boundary=(0,)*len(layer[0])
        layer=[tuple(r+medium[i%2]*m+medium[2]*l for l,m,r in zip(left,here,right,strict=True))
               for i,(left,here,right) in enumerate(zip([boundary]+layer,layer,layer[1:]))]
    return states


def trajectory(p,medium,index):
    """Deterministic legal inputs including collisions and widely separated events."""
    n=2*p
    signal=[place(3,(i*i+2*index*i+1)%3,VALUES[(i+index)%4]) for i in range(n+1)]
    target,middle,start=(((0,1),(1,2),(2,1)),((0,1),(0,1),(0,2)),
                         ((2,-2),(1,-1),(1,-2)),((1,-1),(2,2),(1,1)))[index]
    for t,v in zip((n,p,0),(target,middle,start),strict=True):
        signal[t]=place(3,*v)
    z=reconstruct(signal,medium)
    check(simulate(z,medium)==signal,"direct physical evolution")
    return z,signal


def mixtures(p,scales):
    """Enumerate all 1,728 event arrangements, grouping by their common emitted vector."""
    locations=tuple(product(range(3),VALUES))
    for case in product(locations,repeat=3):
        observed=[0]*3
        for (i,v),s in zip(case,scales,strict=True):
            observed[i]=(observed[i]+v*s)%p
        yield case[0][0],tuple(observed),case


@lru_cache(maxsize=400)
def certify(p,scales):
    """Test global identifiability and build the feature masks from the raw events."""
    samples={}
    roles={}
    for label,out,case in mixtures(p,scales):
        if samples.setdefault(out,label)!=label:
            return None
        for j,x in enumerate(out):
            active=sum(1<<i for i,(loc,val) in enumerate(case) if j==loc)
            roles[x]=roles.get(x,0)|(1<<active)
    return roles,samples


def scorebook(roles,model):
    return {x:sum(w for j,w in enumerate(model["weights"]) if (bitset>>j)&1)
            for x,bitset in roles.items()}


def margin(tab,samples):
    return min(tab[obs[true]]-max(tab[x] for i,x in enumerate(obs) if i!=true)
               for obs,true in samples.items())


def radial(p,x):
    return min(x%p,(-x)%p)


def accepted_scales(p,samples):
    return [i for i in range(1,p) if all(
        radial(p,i*obs[true])>max(radial(p,i*x) for j,x in enumerate(obs) if j!=true)
        for obs,true in samples.items())]


def inverse(p):
    """Generate coefficients of the inverse boundary polynomials modulo p."""
    rows=[[1],[p-2,1]]
    for n in range(2,2*p+1):
        lo=rows[-2]+[0,0]
        hi=rows[-1]+[0]
        rows.append([(hi[j-1]-2*hi[j]-9*lo[j])%p for j in range(n+1)])
    return rows


def compare_all_pairs(p):
    rows=inverse(p)
    target=rows[-1]
    n=2*p
    # A different nonzero coefficient at the last site just rescales the output.
    base=sum(bool(v) for v in target[:-1])
    minimum=(base,-1,0)
    inv=[0]+[pow(v,-1,p) for v in range(1,p)]
    count=1
    special=False
    for i,other in enumerate(rows[:-1]):
        removed=Counter()
        new=0
        for x,y in zip(target,other):
            if y and x:
                removed[-x*inv[y]%p]+=1
            if y and not x:
                new+=1
        for b in range(1,p):
            size=base+new-removed[b]
            if i==n-2 and b==p-9:
                check([(j,(v+b*w)%p) for j,(v,w) in enumerate(zip(target,other+[0,0],strict=True))
                       if (v+b*w)%p]==[(0,p-14),(p,p-4),(n,1)],"exceptional filter")
                special=True
            else:
                minimum=min(minimum,(size,i,b))
                count+=1
    check(special and count==n*(p-1) and minimum[0]*3>=p-1,"coverage or thin rival")
    check(target[p-2]==p-18 and target[n-2]==9,"coefficient endpoints")
    return minimum


def taps(last,earlier,p,u):
    return [[j,c] for j,x in enumerate(last) if (c:=(u*x+(earlier[j] if j<len(earlier) else 0))%p)]


def replay(rows,cap,policy):
    """Independently rank all surviving actions and enumerate scales on the winning row."""
    initial,modulus,grid,options=possible(rows[-1],cap)
    fallback=taps(rows[-1],[],modulus,1)
    if not options:
        return [],fallback,None
    _,_,t=max((linear(policy,f),-p,t) for p,t,f,low in options)
    cost,p,u=min((r,p,u) for p,j,_,_ in options if j==t
                 for r,u in [choice(p,grid[p],rows[t])])
    log=[[t,[cost,p,u],min(cost,initial)]]
    if cost>=initial:
        return log,fallback,None
    candidate=taps(rows[-1],rows[t],p,u)
    check(len(candidate)==cost,"bad selected tap count")
    after=None
    if t>0 and candidate[0][0]==0 and certify(p,(u,1,-candidate[0][1])):
        after=candidate[1:]
    return log,candidate,after


def previous_panel(study,policy):
    panel=archive("results/response-test/panel.zlib")
    effects=[]
    counts={key:Counter() for key in RULES}
    check(len(panel)==256,"wrong original panel")
    for spec,versions in panel:
        tag,order,args,nonce,terminal,fingerprint=spec
        rows=generate(tag.split("-")[0],args,order)
        check(digest(rows)==fingerprint and digest(rows[-1])==terminal,"wrong instrument")
        _,_,best,_,_,runs=versions[0]
        check(set(runs)==set(counts),"missing policy")
        for key,(_,_,(program,*_)) in runs.items():
            n,t,p,u=program
            counts[key].update(cases=1,reads=n,after=n)
            if t<=0:
                continue
            original=taps(rows[-1],rows[t],p,u)
            check(len(original)==n,"wrong original cost")
            if original[0][0]!=0:
                continue
            counts[key]["eligible"]+=1
            obs=certify(p,(u,1,-original[0][1]))
            if obs:
                roles,samples=obs
                check(margin(scorebook(roles,policy),samples)>0,"unverified deletion")
                effects.append([tag,key,t,p,u,original])
                counts[key]["success"]+=1
                counts[key]["after"]-=1
                counts[key]["below_old_optimum"]+=int(n==best)
    check(pack(study["improved"])==pack(effects) and pack(counts)==pack(study["summary"]),
          "different archive intervention")
    return counts["final"]


def verify():
    data=json.loads((ROOT/"filters.json").read_bytes())
    selector=Path("model/response.json").read_bytes()
    check(sha256(selector).hexdigest()=="4ab2b806a03d330999907109850d83cab7d506d3cc216bbc197668fbf790f6cc",
          "selector identity")
    trained=archive(ROOT/"training.zlib")["policies"]
    model=trained["final"]
    check(pack(model)==Path("model/routed.json").read_bytes() and
          sha256(pack(model)).hexdigest()=="cc40f70da87f4c078ec9993cb1b29be02d1d79eb3e6748c66da44d9626a5152b",
          "decoder identity")
    result=previous_panel(data,model)
    print("all archived policies, final",dict(result))
    measures=[]
    for family in ("weighted","replay"):
        expected=[p for p in bases(127) if p>=(41 if family=="weighted" else 29)]
        for p,spec in zip(expected,data[family],strict=True):
            a,b,c=spec["medium"]
            check(spec["p"]==p and all(type(z) is int for z in (a,b,c)),"setting")
            if family=="weighted":
                check([a,b,c]==[2,2,9],"weighted medium")
            else:
                check(a==2 and 0<=b<p and 0<=c<p and
                      (5*(a+b)-1)%p==0 and (2*c-a*b-a-b)%p==0,"replay medium")
            rows=generate("layers",[a,b,c,c],2*p)
            log,old,new=replay(rows,max(p,59),json.loads(selector))
            check(pack([log,old,new])==pack([spec["history"],spec["original"],spec["learned"]]),
                  "learned calibration failed")
            u=next(k for k in range(1,p) if ((a+b)*k+1)%p==0)
            original=taps(rows[-1],rows[p],p,u)
            check(original==spec["calibrated"] and original==[[0,u*(2*c-a*b)%p],
                  [2*p-2,-c*u%p],[2*p,u]],"wrong coefficient identity")
            roles,samples=certify(p,(u,1,-original[0][1]))
            margins={name:margin(scorebook(roles,policy),samples) for name,policy in trained.items()}
            check(sorted(k for k,val in margins.items() if val>0)==spec["certified"],"checkpoint results")
            check(margins["final"]>0 and (margins["no_replay"]<=0)==(family=="replay"),"replay effect")
            valid=accepted_scales(p,samples)
            check(bool(valid)==(family=="replay"),"unexpected radial rule")
            tab=scorebook(roles,model)
            for i in range(4):
                z,signals=trajectory(p,(a,b,c),i)
                observation=tuple(sum(f*z[t][j] for t,f in original[1:])%p for j in range(3))
                correct=next(j for j,x in enumerate(signals[-1]) if x)
                check(samples[observation]==correct and tab[observation[correct]]>
                      max(tab[v] for j,v in enumerate(observation) if j!=correct),"physical prediction")
                if family=="replay" and i==1:
                    check((roles[observation[0]],roles[0])==(212,65),"unexpected transfer pair")
            measures.append([family,p,len(samples),margins["final"],margins["no_replay"],len(valid)])
        print(family,len(expected),"independent calibrations, symbol checks and trajectories")
    # Include two extra orders outside the selector's supported period range.
    summary=[]
    for p in [q for q in bases(127) if q>38]+[199,251]:
        summary.append([p,*compare_all_pairs(p)])
    check(sum(1 for p,_,_,_ in summary if p%3==1)>0,"missing exact witnesses")
    return pack(dict(panel=result,systems=measures,competing_filters=summary,
                     trajectories=len(measures)*4,placements=len(measures)*1728,
                     normalized_alternatives=sum(2*p*(p-1) for p,*_ in summary)))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    data=verify()
    dest=ROOT/"physical.json"
    if args.record:
        with dest.open("xb") as fp:
            fp.write(data)
    check(data==dest.read_bytes(),"physical record differs")
    print("verified",[(k,x) for k,x in json.loads(data).items() if type(x) is int])
