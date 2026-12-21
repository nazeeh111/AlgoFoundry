"""Independent replay of the 32-weight experiment and all its comparators.

Reconstruct the moment equations, covariance and physical response of
each innovation with rational linear algebra. No designer imports.
Only the independent diagnostic enumerates all binary continuations.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256,sha512
from math import sqrt,log,log1p,exp
from pathlib import Path
from random import Random
import argparse
import json
import runpy
import zlib
import numpy as np
from safetensors.numpy import load_file

HERE=Path(__file__).parent
signals=runpy.run_path(str(HERE/"prediction.py"))
old=runpy.run_path(str(HERE/"round_replay.py"))
check,dot,read,save,digest=(old[k] for k in ("check","dot","read","save","digest"))
SEEDS=(101,211,307,401,503)
MODES=("learn","broken","repeat","last","reverse","flat","no_next","no_phase",
       "uniform","forced","excess","evolve")
BASE=("residual","floor")
KNOTS=(.25,.5,.75,1.,1.25,1.5,2.)
HAND=BASE+tuple(f"{tag}-{k:g}" for tag in ("uniform","phase","first") for k in KNOTS)
FEATURES=HAND+("distance","quadratic","log_energy","inverse","absolute","peak","peak_square")
FIXED=tuple(k for k in FEATURES if k not in ("log_energy","peak_square"))
LEGACY={"order-"+k:k for k in ("first","smallest","tournament","penalty","worst")}
LEGACY.update({f"prior-{k}":f"learn-{k}-101" for k in (0,96,192,288)})
LEGACY.update({"prior-joint":"joint-288-101","prior-short":"short-2"})
TREE={"uniform":None,"residual":"residual","phase":"phase-0.75","energy":"quadratic",
      "initial":"learn-0-101","middle":"learn-192-101","final":"learn-288-101","ridge":"ridge-0.01"}
AGENTS=(*TREE,"random","portfolio")
PORTFOLIO=("residual","phase-0.75","first-1.25","uniform-0.5","quadratic","inverse","peak","distance")


def expected(seed,fixture):
    for l in range(2 if fixture else 6):
        for s in ([3,4,5] if fixture else range(4,9)):
            for tag in ("cycle","surface"):
                surface=tag=="surface"
                k=l+1 if fixture else (l+3 if surface else 4+2*l)
                extra=[]
                if surface:
                    grid={(i,j) for i in range(k+1) for j in range(k+1-i)}
                    data=sha512(f"{seed}/array/{l}/{s}".encode()).digest()
                    for byte in data[:s]:
                        avail=[]
                        for i in range(max(x[0] for x in grid)+2):
                            j=0
                            while (i,j) in grid:
                                j+=1
                            if not i or (i-1,j) in grid:
                                avail.append((i,j))
                        pt=avail[byte%len(avail)]
                        extra.append(list(pt))
                        grid.add(pt)
                for phase in ("standard","unequal","shift"):
                    lag=1+int(phase=="shift")
                    p=0 if surface else 1+lag
                    h=0 if surface else k//3
                    m=len(grid) if surface else k+1+(p-1)*(1+h)+s
                    raw=sha512(f"{seed}/{tag}/{l}/{s}/errors".encode()).digest()
                    key=f"{tag}-{k:02}-{s:02}-{phase}"
                    yield key,dict(family=tag,degree=k,lag=lag,period=p,drift=h,size=s,extras=extra,
                         tolerance="1/100",noise=[v%13+8 for v in raw[:m]] if phase=="unequal" else [])


def start(doc,system=None):
    M,target,b,cols=signals["system"](doc["spec"]) if system is None else system
    s=len(cols)
    w=doc["spec"]["noise"] or [1]*len(b)
    H=list(zip(*cols))
    J=doc["inactive"]
    row=list(map(F,doc["row"]))
    g=list(map(F,doc["dual"]))
    C=1<<doc["bits"]
    budget=F(doc["real"])*F(doc["spec"]["tolerance"])
    T=old["inverse"]([H[j] for j in J])
    point=[-dot(x,[b[j] for j in J]) for x in T]
    axes=[]
    for col in zip(*T):
        for sign in (-1,1):
            shift=[sign*dot(r,col) for r in H]
            width=old["ray"](row,shift,w,budget)
            axes.append([sign*t*width*C for t in col])
    d=[sum(v)/(s+1) for v in zip(*axes)]
    mean=[x*C+z for x,z in zip(point,d)]
    V=[[(sum(r[i]*r[j] for r in axes)/(s+1)-d[i]*d[j])/(s+2) for j in range(s)]
       for i in range(s)]
    a,den=old["integers"]([v for r in V for v in r])
    P=old["inverse"](V)
    root=old["State"](list(range(s)),old["integers"](mean),[a[i:i+s] for i in range(0,s*s,s)],den,
                      [old["integers"](v)[0] for v in P])
    y=np.asarray([float((C*a+dot(t,mean))*z/(C*budget)) for a,t,z in zip(b,H,w)])
    tilt=np.array([float(u/z) for u,z in zip(g,w)])
    steps=[]
    response=[]
    ids=list(range(s))
    while ids:
        j=min(ids,key=lambda i:V[i][i])
        scale=V[j][j]
        lift={k:V[k][j]/scale for k in ids}
        rho={k:(-1 if V[k][j]<0 else 1)*sqrt(V[k][j]**2/(scale*V[k][k])) for k in ids}
        response.append([float(sum(h[k]*lift[k] for k in ids)*z/(C*budget)) for h,z in zip(H,w)])
        ids.remove(j)
        for i in ids:
            for k in ids:
                V[i][k]-=scale*lift[i]*lift[k]
        steps.append((j,tuple(ids),lift,sqrt(scale),{k:sqrt(V[k][k]) for k in ids},rho))
    return b,H,w,M,target,root,mean,y,tilt,steps,np.asarray(response)


def observe(k,steps,m,y,g,columns):
    j,ids,lift,sd,widths,corr=steps[k]
    nxt=[row[0] for row in steps[k+1:]]
    future=columns[k+1:]
    t=round(m[j])
    alt=t+1 if m[j]>=t else t-1
    def clip(x):
        return round(max(-8.,min(8.,float(x))),7)
    states=[]
    physical=[]
    features=[]
    pilot=[]
    for u in (t,alt):
        diff=u-m[j]
        child={i:m[i]+lift[i]*diff for i in ids}
        z=float(diff)
        readings=y+z*columns[k]
        a=np.abs(readings)
        gap=a-g*readings
        phase={i:float(round(child[i])-child[i]) for i in ids}
        U=np.sqrt(np.sum(future**2,axis=0)/12)
        P=np.sqrt(np.array([phase[i]**2 for i in nxt])@(future**2))
        R=abs(future[0]*phase[nxt[0]])
        physical.append(np.round(np.column_stack((a,gap,U,P,R)),7))
        phase_features=[(1.,clip(abs(z)),clip(log(sd)/3),0.,clip(abs(z)),0.,0.,clip(abs(t-m[j])))]
        for i in ids:
            v=phase[i]
            ratio=sd/widths[i]
            phase_features.append((0.,clip(abs(v)),clip(log(widths[i])/3),clip(log(ratio)/3),
                clip(abs(v)*ratio),clip(abs(corr[i])),clip(4*z*v*corr[i]),clip(abs(round(m[i])-m[i]))))
        pilot.append(phase_features)
        largest=np.cumsum(np.abs(future[::-1])*np.array([.5]+[1.]*(len(future)-1))[:,None],axis=0)[-1]
        lower=(np.maximum(0,a-largest)*(1.-np.sign(readings)*g)).sum()
        extras=[np.maximum(0,u*scale-a).sum() for scale in (U,P,R) for u in KNOTS]
        e=np.asarray([r[4] for r in phase_features])
        energy=(e*e).sum()
        features.append(np.round([gap.sum(),lower,*extras,abs(z),energy,np.log1p(energy/sd**2),
             e[0]**2+max(e[1:])**2,sum(e),max(e),max(e)**2],7))
        states.append((u,child,readings))
    return (np.array(physical),np.array(features),np.array(pilot)),states


def expand(doc,world):
    b,H,w,M,target,root,mean,y,g,steps,columns=world
    C=1<<doc["bits"]
    cap=F(doc["real"])*(1+F(doc["spec"]["tolerance"]))*C
    seen={}
    outcomes={}
    def visit(prefix,m,signal,assignment):
        k=len(prefix)
        label=steps[k][0]
        if k==len(steps)-1:
            assignment[label]=round(m[label])
            coords=[assignment[i] for i in range(len(steps))]
            x=[v*C+dot(h,coords) for v,h in zip(b,H)]
            cost=dot(w,map(abs,x))
            outcomes[prefix]=(coords,cost,cost<=cap)
            return
        obs,children=observe(k,steps,m,signal,g,columns)
        seen[prefix]=obs
        for i,(value,u,row) in enumerate(children):
            assignment[label]=value
            visit(prefix+(i,),u,row,assignment)
    visit((),mean,y,{})
    check(len({tuple(v) for v,n,hit in outcomes.values()})==len(outcomes)==2**(len(steps)-1),
          "duplicate integer output")
    return seen,outcomes


def reference_contrast(r):
    # An earlier 3-axis example whose full signed geometry is also
    # checked independently against all signs by round_obstruction.py.
    q=old["proof"]
    spec=r["spec"]
    sites,goal=q["response"](spec)
    b=q["origin"](sites,goal,1)
    cols=q["chart"](spec)
    M=[[a**k for a in sites] for k in range(len(goal))]
    doc=dict(spec=spec,real=r["real"],bits=r["bits"],inactive=[2,4,6],
             row=[str(F(x,14)) for x in (2,-5,0,7,0,-7,0,5,-2)],
             dual=[str(F(x,70)) for x in (210,-140,115,140,-104,-280,-95,280,-210)])
    env=start(doc,(M,goal,b,cols))
    seen,leaves=expand(doc,env)
    check([z[1] for z in leaves.values()]==r["costs"],"training example costs")
    return np.array([seen[k][1] for k in ((),(0,),(1,))])


class Models:
    def __init__(self,base,cache,manifest):
        self.legacy=old["policies"](base)
        self.terms={}
        controls=read(base/"marginal-controls.json")
        check(controls["features"]==list(FEATURES),"feature definitions")
        self.scale=np.asarray(controls["scale"])
        self.ridge={k:np.asarray(v) for k,v in controls["weights"].items()}
        self.pilot=read(base/"adjacent-pilots/phases.json")["trials"]["learn"]["weights"]["192"]
        for seed in SEEDS:
            for kind in MODES:
                data=read(base/f"marginal-fit/{kind}-{seed}.json")
                check(data["seed"]==seed and data["mode"]==kind and data["steps"]==96,"fit")
                check(len(data["history"])==(36 if kind=="evolve" else 288),"updates")
                for t in ((0,96,192,288) if kind=="learn" else [288]):
                    w=data["checkpoints"][str(t)]
                    name=f"{kind}-{t}-{seed}" if kind=="learn" else f"{kind}-{seed}"
                    if name=="learn-288-101":
                        card=read(Path("model/marginal.json"))
                        check(digest("model/marginal.safetensors")==card["sha256"] and
                              card["weights"]==w=={k:a.tolist() for k,a in
                              load_file("model/marginal.safetensors").items()},"marginal weight identity")
                    mass=np.array(w["mass"])
                    p=np.exp(mass-mass.max())
                    self.terms[name]=(np.logaddexp(0,w["program"]),p/p.sum())
        self.names=set(self.terms)|set(self.ridge)|set(FIXED)|set(LEGACY)|{"phase-pilot","memory"}
        check(self.names==set(manifest["policies"]) and len(self.names)==120,"policy inventory")
        memory=[]
        values=[]
        for k in sorted(controls["files"],key=lambda v:(
                0 if v[0].isdigit() else 1 if v.startswith(("forecast-","block-")) else 2,v)):
            path=base/f"marginal-source/{k}.json"
            check(digest(path)==controls["files"][k],"training source hash")
            row=read(path)
            raw=zlib.decompress((cache/(k+".z")).read_bytes())
            check(sha256(raw).hexdigest()==row["digest"],"source cache")
            count=len(row["costs"])-1
            contrasts=np.frombuffer(raw,dtype="<f8")[-count*60:].reshape(count,2,30)
            if k=="0-026":
                direct=reference_contrast(row)
                check(np.array_equal(direct,contrasts),"univariate sensor observation")
                offset=len(values)
                neutral=(direct[:,0]-direct[:,1])/self.scale
            memory.append(contrasts[:,0]-contrasts[:,1])
            R=F(row["real"])*(1<<row["bits"])
            slack=F(row["limit"])*(1<<row["bits"])-R
            obj=[int(x>R+slack)+.25*log1p(min(10,float((x-R)/slack))) for x in row["costs"]]
            action=[]
            while len(obj)>1:
                a,b=obj[::2],obj[1::2]
                action=[(x>y)-(x<y) for x,y in zip(a,b)]+action
                obj=list(map(min,a,b))
            values.extend(action)
        X=np.concatenate(memory)
        check(np.allclose(np.sqrt((X*X).mean(axis=0)).clip(1.e-6),self.scale,rtol=1.e-12,atol=1.e-12),
              "retrieval normalization")
        self.memory=X/self.scale
        check(np.array_equal(self.memory[offset:offset+3],neutral),"scaled contrast")
        d1=np.sum((neutral[:,None]-neutral[None,:])**2,axis=2)
        s=self.memory[offset:offset+3]
        d2=np.array([[dot(x-y,x-y) for x in s] for y in s])
        check(np.allclose(d1,d2,atol=1.e-12,rtol=1.e-12),"scaled distance")
        self.values=np.asarray(values)
        check(len(values)==len(self.memory)==controls["observations"],"memory size")

    def scores(self,name,obs):
        x,v,r=obs
        if name in self.terms:
            A,p=self.terms[name]
            if name.startswith(("no_next-","no_phase-")):
                A=A.copy()
                A[(2 if name.startswith("no_next-") else 1):]=0
            extra=np.maximum(np.matmul(x[:,:,2:],A)-x[:,:,0:1],0.)
            return (x[:,:,1]+extra@p).sum(axis=1)
        if name in self.ridge:
            return v@self.ridge[name]
        if name=="memory":
            offset=(v[0]-v[1])/self.scale
            dist=np.einsum("ij,ij->i",self.memory-offset,self.memory-offset)
            self.matches+=int(dist.min()<1.e-12)
            near=np.lexsort((np.arange(len(dist)),np.round(dist,7)))[:5]
            return float(self.values[near].sum()),0.
        if name=="phase-pilot":
            w=self.pilot
            m=r.reshape(-1,8)
            q=m@w["direct"]+np.tanh(m@w["matrix"]+w["bias"])@w["out"]
            near,far=q.reshape(2,-1).sum(axis=1)
            return round(float(far-near),6),0.
        if name in HAND and name!="floor":
            y=x[:,:,1].sum(axis=1)
            if name!="residual":
                channel,mult=name.split("-")
                j=["uniform","phase","first"].index(channel)+2
                y+=np.maximum(0.,float(mult)*x[:,:,j]-x[:,:,0]).sum(axis=1)
            return y
        return v[:,FEATURES.index(name)]


def legacy(name,row,env,models,C,cap):
    b,H,w,M,target,root,*_=env
    coords=[None]*len(root.labels)
    z=root
    order=[]
    while z.labels:
        j=0 if len(z.labels)==1 else z.choose(LEGACY[name],models.legacy)
        coords[z.labels[j]]=z.result[j]
        order.append(z.labels[j])
        if len(z.labels)==1:
            break
        z=z.take(j)
    check(order==row["order"] and coords==row["coords"],"ordering replay "+name)
    x=[C*a+dot(col,coords) for a,col in zip(b,H)]
    check([dot(v,x) for v in M]==[C*t for t in target],"legacy response")
    cost=dot(w,map(abs,x))
    check(row["cost"]==cost and row["success"] is (cost<=cap),"older proposal outcome")


def complete(row,outcomes):
    path=tuple(row["choices"])
    check(path in outcomes and all(type(v) is int for v in path),"path")
    v,n,ok=outcomes[path]
    check(v==row["coords"] and all(type(i) is int for i in v) and type(row["cost"]) is int
          and n==row["cost"] and row["success"] is ok,"wrong terminal")
    return path


def p_far(name,obs,models):
    if name=="uniform":
        return .5
    x,y=models.scores(TREE[name],obs)
    sign=round(float(x-y),6)
    if not sign:
        return .5
    a=x-y if name=="ridge" else 16*(log1p(x)-log1p(y))
    bound=max(1.e-5,min(abs(a),14.))
    return float(1/(1+np.exp(bound if sign<0 else -bound)))


def check_search(record,seen,outcomes,models,seed):
    doc=record["reference"]["proof"]
    R=F(doc["real"])*(1<<doc["bits"])
    slack=R*F(doc["spec"]["tolerance"])
    steps=doc["spec"]["size"]-1
    key=record["key"]
    n=min(8,2**steps)
    sampled=Random(f"{seed}/paths/{key}").sample(range(2**steps),n)
    check(set(record["agents"])==set(AGENTS),"agents")
    decisions=0
    for name,row in record["agents"].items():
        check(len(row["history"])==n,"budget")
        tried=[]
        priors={}
        for i,attempt in enumerate(row["history"]):
            path=complete(attempt,outcomes)
            if name=="portfolio":
                check(tuple(record["actors"][PORTFOLIO[i]]["choices"])==path,"portfolio")
            elif name=="random":
                check(int("".join(map(str,path)),2)==sampled[i],"random")
            else:
                for j,label in enumerate(path):
                    prefix=path[:j]
                    if prefix not in priors:
                        priors[prefix]=p_far(name,seen[prefix],models)
                    visits=[(z[j],reward) for z,reward in tried if z[:j]==prefix]
                    def score(k):
                        v=[y for x,y in visits if x==k]
                        if len(v)>=2**(steps-j-1):
                            return -1.
                        p=priors[prefix] if k==1 else 1-priors[prefix]
                        mean=sum(v)/len(v) if v else 0.
                        return round(mean+1.4*p*sqrt(1+len(visits))/(1+len(v)),12)
                    check(label==int(score(1)>score(0)) and score(label)>=0,
                          f"{key} {name} bad tree priority {i},{j}")
                    decisions+=1
            reward=1/(1+float((attempt["cost"]-R)/slack))
            tried.append((path,reward))
        check(name=="portfolio" or len({t for t,y in tried})==n,"duplicate path")
        expected=dict(visits=steps*n,terminal=n,unique=len(set(t for t,y in tried)),
            prefixes=sum(len({u[:k] for u,y in tried}) for k in range(steps)),
            prior_calls=len(priors),scored=0 if name in ("uniform","random") else
            steps*n if name=="portfolio" else len(priors))
        check(row["work"]==expected,"search work")
        if name in TREE and name!="uniform":
            check(tried[0][0]==tuple(record["actors"][TREE[name]]["choices"]),"first action")
    return decisions


def one(d,models,seed):
    ref=d["reference"]
    doc=ref["proof"]
    if doc is None:
        check(ref["status"] in ("cap","precision") and not d["actors"] and not d["agents"],
              "unresolved labeling")
        return {"unresolved":1}
    check(doc["spec"]==d["spec"] and ref["status"]=="success","specification")
    nodes=signals["verify"](doc)
    check(ref["work"]["integer_witnesses"]==1 and
          ref["work"]["fixed_children"]<=ref["work"]["continuous"],"solver work")
    check(not any(d["actors"]["distance"]["choices"]) and
          d["actors"]["distance"]["coords"]==d["actors"]["order-smallest"]["coords"],"nearest")
    check(nodes==d["proof_nodes"],"different proof counts")
    env=start(doc)
    steps=env[-2]
    check([t[0] for t in steps]==d["order"],"pivot order")
    obs,outcomes=expand(doc,env)
    check(set(d["actors"])==models.names,"missing single choice")
    models.matches=0
    C=1<<doc["bits"]
    cap=F(doc["real"])*C*(1+F(doc["spec"]["tolerance"]))
    for name,row in d["actors"].items():
        if name in LEGACY:
            legacy(name,row,env,models,C,cap)
        else:
            path=complete(row,outcomes)
            for j,i in enumerate(path):
                a,b=models.scores(name,obs[path[:j]])
                check(i==int(round(float(a-b),6)>0),
                      f"{d['key']} {name} chose {i} at {j}, expected margin {a-b}")
    m=d["actors"]["memory"]
    check(m["matches"]==models.matches and m["comparisons"]==len(models.memory)*(len(steps)-1),
          "retrieval work")
    tree=check_search(d,obs,outcomes,models,seed)
    b,H,weights,M,target=env[:5]
    for v,n,good in outcomes.values():
        x=[z*C+dot(u,v) for z,u in zip(b,H)]
        check(all(dot(p,x)==q*C for p,q in zip(M,target)),"invalid path")
    return dict(resolved=1,proof_nodes=nodes,actors=len(models.names),
        valid=sum(q["success"] for q in d["actors"].values()),steps=(len(steps)-1)*len(models.names),
        leaves=len(outcomes),viable=sum(good for v,n,good in outcomes.values()),
        reachable=int(any(good for v,n,good in outcomes.values())),
        matches=models.matches,distances=m["comparisons"],tree_actions=tree,
        attempts=sum(len(q["history"]) for q in d["agents"].values()))


def audit(root,cache,folder,seed,out,fixture=False):
    manifest=read(folder/"inputs.json")
    check(manifest["seed"]==seed and manifest["fixture"] is fixture and
          manifest["budget"]==8 and manifest["subproblems"]==4096,"experiment identity")
    cases=dict(expected(seed,fixture))
    check(list(cases)==manifest["cases"] and list(AGENTS)==manifest["search"],"schedule")
    check(all(digest(path)==value for path,value in manifest["files"].items()),"changed code")
    check(all(digest(root/path)==v for path,v in manifest["records"].items()),"changed training")
    models=Models(root,cache,manifest)
    totals=Counter()
    results={}
    for i,(key,spec) in enumerate(cases.items(),1):
        d=read(folder/(key+".json"))
        check(d["key"]==key and d["spec"]==spec,"case "+key)
        rec=one(d,models,seed)
        results[key]=rec
        totals.update(rec)
        if i%12==0 or i==len(cases):
            print(i,key,dict(totals),flush=True)
    save(out,dict(records=results,seed=seed,totals=dict(totals)))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--fixture",action="store_true")
    audit(**vars(p.parse_args()))
