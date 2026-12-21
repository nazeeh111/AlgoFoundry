"""Independent signal-to-decision replay for conditional rounding.

Start with the certified real formula. Rebuild each direction in the
integer basis by Gauss-Jordan elimination, find the two endpoints by
integrating slopes, and condition using independently reduced fractions.
No module from the solver or training package is imported.
"""
from fractions import Fraction as F
from collections import Counter
from hashlib import sha256,sha512
from math import factorial,gcd,lcm,sqrt,log,log1p
from pathlib import Path
import argparse
import json
import runpy
import numpy as np
from safetensors.numpy import load_file

proof=runpy.run_path(str(Path(__file__).with_name("round_proof.py")))
verify=proof["verify"]
check=proof["check"]
dot=proof["dot"]
SEEDS=(101,211,307,401,503)
NEURAL=("learn","repeat","last","flat","reverse","broken","linear","unary",
        "coupling","blind","fail","excess","evolve")
FIXED=("first","smallest","largest","easiest","exposed","tournament",
       "penalty","worst","minimax","mean")
DIRECT=("nearest","damped","quadratic","quadratic-first","quadratic-exposed",
        "no-dual","no-shift","plain-weight")
RAW=("raw-smallest","raw-tournament","raw-learn-0-101","raw-learn-288-101")
EXTRAS=("defer-first","defer-smallest","defer-tournament","defer-learn-288-101")


def read(path):
    return json.loads(Path(path).read_bytes())


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def save(path,obj):
    data=(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if path.exists():
        check(path.read_bytes()==data,"replay differs")
    else:
        with path.open("xb") as f:
            f.write(data)


def cases(seed,fixture=False):
    for k in ((2,3) if fixture else (4,7,10,13,16,20,24)):
        for s in ((3,) if fixture else (4,5,6,7,8)):
            payload=sha512((seed+"/rounding/"+str(k)+"/"+str(s)).encode()).digest()
            for group in ("standard","unequal","shift"):
                w=[] if group!="unequal" else [8+(z%13) for z in payload[:k+s+1]]
                for tag in ("change","missing"):
                    d=1 if tag=="missing" else 2
                    if group=="shift":
                        d=3-d
                    yield f"{tag}-{k:02}-{s:02}-{group}",dict(family=tag,k=k,size=s,
                        lag=d,tolerance="1/100",noise=w)


def inverse(M):
    n=len(M)
    a=[list(map(F,r))+[F(i==j) for j in range(n)] for i,r in enumerate(M)]
    for i in range(n):
        j=next(j for j in range(i,n) if a[j][i])
        a[i],a[j]=a[j],a[i]
        a[i]=[x/a[i][i] for x in a[i]]
        for r in range(n):
            if i!=r and a[r][i]:
                a[r]=[v-a[r][i]*c for v,c in zip(a[r],a[i])]
    return [r[n:] for r in a]


def integers(values):
    den=lcm(*(q.denominator for q in values))
    return [q.numerator*(den//q.denominator) for q in values],den


def shrink(v,d):
    g=gcd(d,*v)
    return [q//g for q in v],d//g


def ray(row,delta,w,slack):
    events=[]
    slope=0
    for x,y,a in zip(row,delta,w):
        if x:
            slope+=y*a*(1 if x>0 else -1)
            if x*y<0:
                events.append((-x/y,2*a*abs(y)))
        else:
            slope+=a*abs(y)
    check(slope>=0,"negative directional derivative")
    t=0
    for u,step in sorted(events):
        if slope*(u-t)>=slack:
            return t+slack/slope
        slack-=slope*(u-t)
        t=u
        slope+=step
    check(slope>0,"unbounded ray")
    return t+slack/slope


def initialize(doc,columns,base):
    s=len(columns)
    C=1<<doc["bits"]
    row=list(map(F,doc["row"]))
    slack=F(doc["real"])*F(doc["spec"]["tolerance"])
    unused=[i for i,x in enumerate(row) if not x]
    check(len(unused)==s,"real support count")
    reverse=inverse([[col[i] for col in columns] for i in unused])
    origin=[-dot(r,[base[i] for i in unused]) for r in reverse]
    signal=list(zip(*columns))
    check(all(dot(u,origin)+b==y for u,b,y in zip(signal,base,row)),"real coordinates")
    rays=[]
    w=doc["spec"]["noise"] or [1]*len(row)
    for col in zip(*reverse):
        for sign in (-1,1):
            distance=ray(row,[sign*dot(u,col) for u in signal],w,slack)
            rays.append([sign*distance*C*z for z in col])
    first=[sum(r)/(s+1) for r in zip(*rays)]
    m=[u*C+d for u,d in zip(origin,first)]
    V=[[F(dot(a,b),s+1)/(s+2)-u*v/(s+2)
        for b,v in zip(zip(*rays),first)] for a,u in zip(zip(*rays),first)]
    precision=inverse(V)
    return integers(m),[integers(v)[0] for v in precision],V


def features(bias,V,labels):
    size=len(bias)
    sigma=[sqrt(v[j]) for j,v in enumerate(V)]
    risks=[u*u/v[i] for i,(u,v) in enumerate(zip(bias,V))]
    energy=np.zeros((size,size))
    coupled=[]
    for j,x in enumerate(bias):
        lines=[]
        for i,y in enumerate(bias):
            if i==j:
                continue
            a=V[i][j]/V[j][j]
            b=V[i][i]-a*V[j][i]
            shifted=y-x*a
            energy[j,i]=risks[j]+(shifted-round(shifted))**2/max(1.e-22,b)
            r=V[i][j]/(sigma[i]*sigma[j])
            lines.append((abs(r),min(3.,abs(x*a)),-.5*log(max(1.e-12,1-r*r)),
                          max(-3.,abs(y)-abs(shifted)),x*y*r))
        corr,jump,shrinkage,pull,prod=zip(*lines)
        n=size-1
        coupled.append([max(corr),sum(corr)/n,sum(jump)/n,max(jump),sum(shrinkage)/n,
             sum(t>.25 for t in shrinkage)/n,sum(pull)/n,min(pull),max(pull),sum(prod)*4/n])
    x=[]
    for j in range(size):
        d=bias[j]
        a=risks[j]
        sd=sigma[j]
        u=[log(sd)/3,log(sd/min(sigma)),4*d*d,log1p(a),a/max(1.e-12,max(risks)),
           abs(d),size/8,labels[j]/8,int(sd==min(sigma)),int(a==max(risks))]
        first=[log1p(z) for i,z in enumerate(energy[j,:]) if i!=j]
        second=[log1p(z) for i,z in enumerate(energy[:,j]) if i!=j]
        t=[a-b for a,b in zip(first,second)]
        plus=[max(z,0.) for z in t]
        minus=[max(-z,0.) for z in t]
        v=[sum(plus)/n,max(plus),sum(minus)/n,max(minus),
           sum(int(z< -1.e-9)-int(z>1.e-9) for z in t)/n,sum(abs(z)>1.e-9 for z in t)/n,
           sum(abs(z)*z for z in t)/n,sum(first)/n,max(first),min(first)-log1p(a)]
        x.append([round(max(-20.,min(20.,q)),7) for q in u+coupled[j]+v])
    return np.array(x),risks,energy.tolist()


class State:
    def __init__(self,labels,mean,cov,den,precision):
        self.labels=labels
        self.u,self.d=mean
        self.M=cov
        self.scale=den
        self.P=precision
        self.result=[round(F(a,self.d)) for a in self.u]
        self.children={}
        self.marks=[]
        if len(labels)>1:
            err=[z*self.d-y for z,y in zip(self.result,self.u)]
            for j,t in zip(labels,self.result):
                slope=dot(err,[precision[j][i] for i in labels])
                when_last=t-F(slope,precision[j][j]*self.d)
                self.marks.append(int(round(when_last)!=t))
            v=[[a/den for a in row] for row in cov]
            self.x,self.risk,self.energy=features([a/self.d for a in err],v,labels)

    def take(self,j):
        if j not in self.children:
            others=[i for i in range(len(self.labels)) if i!=j]
            m=self.M
            p=m[j][j]
            diff=self.result[j]*self.d-self.u[j]
            y=shrink([self.u[i]*p+diff*m[i][j] for i in others],self.d*p)
            v,h=shrink([m[i][k]*p-m[i][j]*m[j][k] for i in others for k in others],self.scale*p)
            width=len(others)
            K=[v[i:i+width] for i in range(0,len(v),width)]
            self.children[j]=State([self.labels[i] for i in others],y,K,h,self.P)
        return self.children[j]

    def score(self,rule,j):
        if rule=="first":
            return j
        if rule=="smallest":
            return self.M[j][j]
        if rule=="largest":
            return -self.M[j][j]
        loss=[v-self.energy[k][j] for k,v in enumerate(self.energy[j]) if j!=k]
        return round({"easiest":self.risk[j],"exposed":-self.risk[j],
                 "tournament":sum(int(d>1.e-9)-int(d< -1.e-9) for d in loss),
                 "penalty":sum(max(0.,d) for d in loss),"worst":max(0.,max(loss)),
                 "minimax":max(self.energy[j]),"mean":sum(self.energy[j])}[rule],8)

    def choose(self,name,models):
        allowed=list(range(len(self.labels)))
        if name.startswith("defer-"):
            allowed=[i for i in allowed if not self.marks[i]] or allowed
            name=name[len("defer-"):]
        if name in FIXED:
            return min(allowed,key=lambda i:(self.score(name,i),self.M[i][i]))
        if name.startswith("short-"):
            w=models[name]
            return max(allowed,key=lambda i:sum(int(round(1.e7*float(z)))*t for z,t in zip(self.x[i],w)))
        x=self.x[allowed].copy()
        if name.startswith(("joint-","shuffled-","blank-")):
            x[:,7]=0. if name.startswith("blank-") else self.marks
        w=models[name]
        score=np.dot(x,w["direct"])+np.dot(np.tanh(np.dot(x,w["matrix"])+w["bias"]),w["out"])
        return allowed[int(np.rint(1.e6*score).argmax())]


def chart(document):
    spec=document["spec"]
    points,goal=proof["response"](spec)
    b=proof["origin"](points,goal,1)
    cols=proof["chart"](spec)
    m,prec,V=initialize(document,cols,b)
    v,d=integers([x for r in V for x in r])
    s=spec["size"]
    root=State(list(range(s)),m,[v[i:i+s] for i in range(0,len(v),s)],d,prec)
    return root,points,goal,b,list(zip(*cols))


def policies(src):
    models={}
    for seed in SEEDS:
        for group,files in (("round-fit",NEURAL),("round-joint",("joint","blank","shuffled"))):
            for label in files:
                record=read(src/group/f"{label}-{seed}.json")
                check(record["seed"]==seed and record.get("input",record["mode"])==label,
                      "wrong checkpoint")
                check(record["steps"]==96 and len(record["history"])==(36 if label=="evolve" else 288),
                      "wrong number of updates")
                for step in ((0,96,192,288) if label in ("learn","joint") else (288,)):
                    name=(f"{label}-{step}-{seed}" if group=="round-joint" or label=="learn"
                          else f"{label}-{seed}")
                    w=record["checkpoints"][str(step)]
                    if label in ("learn","joint") and seed==101 and step==288:
                        stem="model/round"+("-joint" if label=="joint" else "")
                        obj=read(stem+".json")
                        check(obj["weights"]==w and digest(stem+".safetensors")==obj["sha256"] and
                            {k:z.tolist() for k,z in load_file(stem+".safetensors").items()}==w,
                            "weight mismatch")
                    models[name]={k:np.asarray(x,dtype=float) for k,x in w.items()}
    packets=read(src/"round-short.json")["sequence"]
    for i,item in enumerate(packets):
        models[f"short-{i}"]=item["rule"]
    check(len(models)==113 and packets[-1]["rule"]==read("model/round-short.json")["weights"],
          "incomplete model set")
    return models


def audit_attempt(record,data,geometry,rule=None,models=None):
    root,sites,goal,origin,H=geometry
    spec=data["spec"]
    C=1<<data["bits"]
    weights=spec["noise"] or [1]*len(sites)
    complete=record["coords"]
    check(len(complete)==spec["size"] and all(type(v) is int for v in complete) and
          sorted(record["order"])==list(range(spec["size"])),"invalid choices")
    visits=0
    if rule not in DIRECT and rule not in RAW:
        z=root
        for i in record["order"]:
            j=z.labels.index(i)
            if rule and rule!="memory" and len(z.labels)>1:
                check(z.choose(rule,models)==j,f"{rule} chose a different coordinate")
                visits+=1
            check(complete[i]==z.result[j],"inconsistent rounding")
            if len(z.labels)>1:
                z=z.take(j)
    signal=[C*b+dot(d,complete) for b,d in zip(origin,H)]
    check("x" not in record or list(record["x"])==signal,"incorrect coordinates")
    if rule in RAW:
        delta=[a-b*C for a,b in zip(signal,origin)]
        if spec["family"]=="missing":
            delta.insert(spec["lag"],0)
        for _ in range(spec["k"]+1):
            for i in range(1,len(delta)):
                delta[i]+=delta[i-1]
            check(delta.pop()==0,"not divisible")
        if spec["family"]=="missing":
            delta.pop(spec["lag"])
        check(delta==record["raw"],"different raw coordinates")
    proof["legal"](signal,sites,goal,C)
    actual=dot(weights,map(abs,signal))
    permitted=C*F(data["real"])*(1+F(spec["tolerance"]))
    check(record["cost"]==actual and record["success"] is (actual<=permitted),
          "incorrect signal budget")
    return visits


def one(row,key,spec,models,agents=None):
    check(row["key"]==key and row["spec"]==spec,"case drift")
    bound=row["threshold"]
    if bound["bits"] is None:
        check(not row["methods"] and set(bound["trials"])=={"corner","mrv-span","tail"} and
              all(t["status"] in ("cap","bits") for t in bound["trials"].values()),"unresolved reference")
        return dict(unresolved=1)
    doc=bound["proof"]
    check(doc["spec"]==spec and doc["bits"]==bound["bits"] and doc["real"]==row["real"] and
          F(row["limit"])==F(101,100)*F(row["real"]) and
          bound["trials"][bound["policy"]]["x"]==doc["x"],"mismatched lower proof")
    nodes=verify(doc)
    check(nodes==bound["nodes"],"tree count")
    geometry=chart(doc)
    expected=set(models)|set(FIXED)|set(DIRECT)|set(EXTRAS)|set(RAW)|{"memory"}
    check(len(expected)==140 and set(row["methods"])==expected,"actor list")
    totals=Counter(cases=1,nodes=nodes)
    for label,data in row["methods"].items():
        visits=audit_attempt(data,doc,geometry,label,models)
        totals.update(decisions=visits,submitted=1,valid=int(data["success"]))
    if agents is not None:
        check(agents["key"]==key and agents["bits"]==doc["bits"] and
            set(agents["rows"])=={"uniform","initial","middle","final","short","tournament","random",
                                   "portfolio"},"agent panel")
        count=min(8,factorial(spec["size"]))
        for name,rec in agents["rows"].items():
            attempts=rec["history"]
            check(len(attempts)==count and (name=="portfolio" or
                 len({tuple(r["order"]) for r in attempts})==count),"agent budget")
            for item in attempts:
                audit_attempt(item,doc,geometry)
                totals.update(probes=1)
            if name not in ("random","portfolio"):
                mapping={"uniform":"first","initial":"learn-0-101","middle":"learn-192-101",
                         "final":"learn-288-101","short":"short-2","tournament":"tournament"}
                check(attempts[0]["order"]==row["methods"][mapping[name]]["order"],"prior mismatch")
    return dict(totals)


def audit(root,folder,seed,out,search=None,fixture=False):
    panel=read(folder/"inputs.json")
    check(panel["fixture"]==fixture and panel["seed"]==seed and
          panel["cases"]==list(dict(cases(seed,fixture))) and len(panel["methods"])==140 and
          panel["limits"]==dict(sections=4096,pairs=1000000,blends=100000),"trial configuration")
    records=[p for group in ("round-source","round-fit","round-joint")
             for p in (root/group).glob("*.json")]+[root/"round-short.json"]
    check(len(records)==277 and panel["records"]=={str(p.relative_to(root)):digest(p) for p in records},
          "different sources or fits")
    check(len(panel["files"])>=30 and all(digest(f)==h for f,h in panel["files"].items()),
          "frozen file changed")
    models=policies(root)
    results={}
    counts=Counter()
    for key,spec in cases(seed,fixture):
        f=key+".json"
        row=read(folder/f)
        agents=read(search/f) if search else None
        if agents:
            check(agents["ref"]==digest(folder/f),"agent input")
        found=one(row,key,spec,models,agents)
        counts.update(found)
        results[key]=found
        print(key,found,flush=True)
    print("Verified",dict(counts),flush=True)
    save(out,dict(seed=seed,counts=dict(counts),records=results))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--search",type=Path)
    p.add_argument("--fixture",action="store_true")
    audit(**vars(p.parse_args()))
