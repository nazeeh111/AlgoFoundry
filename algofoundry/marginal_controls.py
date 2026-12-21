"""Controls fitted on the same sensor counterfactuals, plus frozen comparators."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from math import log1p
import argparse
import numpy as np
from .marginal import INPUTS,Rule,value
from .train_marginal import groups,MODES,SEEDS,STEPS
from .marginal_source import unpack
from .adjacent_signals import FEATURES
from .adjacent_model import Policy,losses,targets
from .round_model import Actor
from .round_sparse import Sparse
from .round_joint import amended
from .rounding import proposal
from .scan import check
from .scan_search import read,save


SINGLE="learn-288-101"
FIXED=tuple(x for x in FEATURES if x not in ("log_energy","peak_square"))
PILOT="phase-pilot"
RIDGE=(.01,.1,1.,10.)
ALIGNED=("order-first","order-smallest","order-tournament","order-penalty","order-worst",
         "prior-0","prior-96","prior-192","prior-288","prior-joint","prior-short")


def identity(p):
    return sha256(Path(p).read_bytes()).hexdigest()


def formula(mode):
    v=np.zeros(len(FEATURES))
    i=FEATURES.index(mode)
    v[i]=1.
    if 2<=i<23:
        v[0]=1.
    return v


def samples(src,cache):
    groups_,hashes=groups(src,cache)
    vectors=[]
    targets_=[]
    for collection in groups_:
        for doc,_ in collection:
            x,q=unpack(doc,cache)
            vectors.append(q[:,0]-q[:,1])
            targets_.append(targets(losses(doc,"learn")))
    return np.concatenate(vectors),np.concatenate(targets_),hashes


def fit_controls(src,cache,out):
    from bench.marginal_development import linear
    X,y,hashes=samples(src,cache)
    fitted={f"ridge-{v}":linear(X,y,v).tolist() for v in RIDGE}
    # Estimate scale without centering. Zero is the origin of every
    # branch cost difference. Do not include any final panel cases.
    scale=np.maximum(1.e-6,np.sqrt(np.mean(X**2,axis=0)))
    save(out,dict(weights=fitted,scale=scale.tolist(),observations=len(X),files=hashes,
                  features=FEATURES))


class Memory:
    def __init__(self,data,labels,scale):
        self.scale=np.asarray(scale)
        self.rows=data/self.scale
        self.labels=np.sign(labels)
        self.clear()

    def clear(self):
        self.comparisons=0
        self.matches=0

    def score(self,features):
        offset=(features[0]-features[1])/self.scale
        diff=self.rows-offset
        distances=np.einsum("ij,ij->i",diff,diff)
        self.comparisons+=len(distances)
        self.matches+=int(distances.min()<1.e-12)
        ids=np.argsort(np.round(distances,7),kind="stable")[:5]
        return float(self.labels[ids].sum())


@dataclass
class Priority:
    name:str
    kind:str
    law:object=None

    def scores(self,x):
        if self.kind=="mixture":
            if self.name.startswith("no_next-"):
                x=x.copy()
                x[:,:,4]=0.
            if self.name.startswith("no_phase-"):
                x=x.copy()
                x[:,:,3:]=0.
            return value(x,self.law.program,self.law.mass)
        if self.kind=="closed":
            base=x[:,:,1].sum(axis=1)
            if self.name=="residual":
                return base
            label,k=self.name.split("-")
            j={"uniform":2,"phase":3,"first":4}[label]
            return base+np.maximum(0.,float(k)*x[:,:,j]-x[:,:,0]).sum(axis=1)
        if self.kind=="feature":
            return x@self.law
        if self.kind=="memory":
            return self.law.score(x),0.
        return self.law.logit(x),0.

    def margin(self,x):
        a,b=self.scores(x)
        return round(float(a-b),6)

    def __call__(self,x):
        return int(self.margin(x)>0)

    def probability(self,x):
        a,b=self.scores(x)
        if self.kind=="mixture" or self.name in ("residual","phase-0.75","quadratic"):
            z=16*(log1p(a)-log1p(b))
        else:
            z=float(a-b)
        v=round(float(a-b),6)
        # Preserve the same first action under rounding and extreme logits.
        z=(min(14.,max(1.e-5,abs(z))) if v>0 else
           -min(14.,max(1.e-5,abs(z))) if v<0 else 0.)
        return 1/(1+np.exp(-z))


def actors(root,cache):
    result={key:Priority(key,"closed" if key=="residual" or "-" in key else "feature",
                         formula(key)) for key in FIXED}
    source=root/"marginal-source"
    controls=read(root/"marginal-controls.json")
    X,y,paths=samples(source,cache)
    check(controls["files"]==paths and len(X)==controls["observations"],"different training data")
    for key,v in controls["weights"].items():
        result[key]=Priority(key,"feature",np.asarray(v))
    result["memory"]=Priority("memory","memory",Memory(X,y,controls["scale"]))
    phase=read(root/"adjacent-pilots/phases.json")["trials"]["learn"]["weights"]["192"]
    result[PILOT]=Priority(PILOT,"phase",Policy(phase))
    folder=root/"marginal-fit"
    config=read(folder/"inputs.json")
    check(config["records"]==paths and set(config["modes"])==set(MODES) and
          tuple(config["seeds"])==SEEDS and config["steps"]==STEPS,"fit manifest")
    for seed in SEEDS:
        for mode in MODES:
            doc=read(folder/f"{mode}-{seed}.json")
            check(doc["seed"]==seed and doc["mode"]==mode,"fit name")
            for t in ((0,96,192,288) if mode=="learn" else (288,)):
                name=f"{mode}-{t}-{seed}" if mode=="learn" else f"{mode}-{seed}"
                w=doc["checkpoints"][str(t)]
                if name==SINGLE:
                    deployment=read("model/marginal.json")
                    check(deployment["features"]==list(INPUTS) and deployment["weights"]==w,
                          "marginal deployment")
                result[name]=Priority(name,"mixture",Rule(w))
    check(len(result)==109,"policy count")
    return result


def previous(root):
    fits=read(root/"round-fit/learn-101.json")["checkpoints"]
    result={k:k[6:] for k in ALIGNED if k.startswith("order-")}
    result.update({f"prior-{k}":Actor(w) for k,w in fits.items()})
    result["prior-short"]=Sparse(read("model/round-short.json")["weights"])
    result["prior-joint"]=Actor(read("model/round-joint.json")["weights"])
    check(set(result)==set(ALIGNED),"previous comparator count")
    return result


def older(opt,base,C,label,rule):
    return (amended(opt,base,C,rule,False) if label=="prior-joint"
            else proposal(opt,base,C,rule))


if __name__=="__main__":
    import time
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    a=p.parse_args()
    start=time.process_time(),time.perf_counter()
    fit_controls(a.src,a.cache,a.out)
    if a.cost:
        save(a.cost,dict(cpu=time.process_time()-start[0],wall=time.perf_counter()-start[1]))
