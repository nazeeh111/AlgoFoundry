"""Learn an edit score from reversible counterfactuals with known solutions.

One task is to choose one row per family so all lag energies coincide.
No selected policy can alter the integer acceptance test.
"""
from dataclasses import dataclass
from hashlib import sha256
import numpy as np
from .periodic import require_prime,verify_lifts
from .scan import check

PLAN="63d75ad7a1e98f30a0a20ef3767f349cc2c3e345"
HIDDEN=16
SCHEMA={"encode":(3,HIDDEN),"decode":(HIDDEN,2),"bias":(2,)}


def random(tag):
    return np.random.default_rng(int.from_bytes(sha256(tag.encode()).digest(),"little"))


def encode(w):
    return {name:a.tolist() for name,a in w.items()}


def decode(data):
    check(set(data)==set(SCHEMA),"unexpected model tensors")
    w={key:np.asarray(data[key],dtype=np.float64) for key in SCHEMA}
    check(all(w[key].shape==shape and np.isfinite(w[key]).all() for key,shape in SCHEMA.items()),
          "tensor shape or value")
    return w


def initialize(seed):
    rnd=random(f"{PLAN}/period-init/{seed}")
    return dict(encode=rnd.normal(0.,.65,(3,HIDDEN)),
                decode=rnd.normal(0.,.02,(HIDDEN,2)),bias=np.zeros(2))


def field(w,spectrum,variance):
    # Shared across axes. The actor sees only two positive scales per axis.
    features=np.empty((len(variance),len(spectrum),3),dtype=np.float64)
    features[:,:,0]=1.
    features[:,:,1]=np.log(np.maximum(1.e-6,spectrum))
    features[:,:,2]=np.log(variance)[:,None]
    layer=np.tanh(features@w["encode"])
    z=np.tanh((layer@w["decode"]+w["bias"])/3.)
    coeff=np.exp(3.*z)
    return coeff,(features,layer,z)


def loss_gradient(w,spectrum,variance,projections,lengths):
    # The known correction is first among the sampled alternatives.
    weights,(features,layer,z)=field(w,spectrum,variance)
    score=-(np.einsum("bij,bj->bi",projections,weights[:,:,0])+
            np.einsum("bij,bj->bi",lengths,weights[:,:,1]))/variance[:,None]
    score-=score.max(axis=1,keepdims=True)
    prob=np.exp(score)
    total=prob.sum(axis=1)
    loss=(np.log(total)-score[:,0]).mean()
    err=prob/total[:,None]
    err[:,0]-=1.
    err/=-len(variance)*variance[:,None]
    dw=np.stack([np.einsum("bi,bij->bj",err,v) for v in (projections,lengths)],axis=2)
    dz=dw*weights*(1.-z*z)
    dh=(dz@w["decode"].T)*(1.-layer*layer)
    return float(loss),dict(bias=dz.sum(axis=(0,1)),
                            decode=layer.reshape(-1,HIDDEN).T@dz.reshape(-1,2),
                            encode=features.reshape(-1,3).T@dh.reshape(-1,HIDDEN))


@dataclass
class Space:
    p:int
    permutation:tuple
    values:np.ndarray
    steps:np.ndarray
    eig:np.ndarray
    axes:np.ndarray
    base:np.ndarray
    classes:np.ndarray

    def representatives(self,state):
        return [[i+self.p*int((a*self.permutation[i]+int(b))%self.p>i)
                 for i in range(self.p)] for a,b in enumerate(state)]

    def residual(self,state):
        return self.base+self.values[np.arange(self.p),state].sum(axis=0)

    def witness(self,state):
        row=self.residual(state)
        if row.max()!=row.min():
            return None
        reps=self.representatives(state)
        verify_lifts(reps,self.p,True)
        return reps


def build(p,permutation=None):
    require_prime(p)
    check(5<=p<=251,"period envelope")
    i=np.arange(p)
    perm=i if permutation is None else np.asarray(permutation)
    check(sorted(perm.tolist())==i.tolist() and perm.dtype.kind in "iu","invalid representation")
    # Affine dictionary is equivalent to the sum-of-residues parameterization.
    rows=i+p*((i[:,None,None]*perm+i[None,:,None])%p>i)
    data=[]
    for t in range(1,1+p//2):
        differences=rows-np.roll(rows,t,axis=2)
        squared=np.sum(differences*differences,axis=2)
        raw=squared-p*t*(p-t)
        check(not np.any(raw%(2*p*p)),"nonintegral increment")
        data.append(raw//(2*p*p))
    v=np.stack(data,axis=2)
    t=i[1:1+p//2]
    base=t*(p-t)//2
    # Remove the common offset. An empirical covariance defines a frame,
    # computed before any edits. Its top h-1 axes span the contrast space.
    centered=v-v.mean(axis=1,keepdims=True)
    centered-=centered.mean(axis=2,keepdims=True)
    z=centered.reshape(-1,len(t))
    eig,mat=np.linalg.eigh(z.T@z/(p*p))
    eig,mat=eig[1:],mat[:,1:]
    unit=float(eig.mean())
    check(unit>0 and np.min(eig)>1.e-10*unit,"rank deficient dictionary")
    axes=mat/np.sqrt(2.*unit)
    keys=(v-v[:,:,:1]).reshape(p*p,-1)
    classes=np.unique(keys,axis=0,return_inverse=True)[1].reshape(p,p)
    return Space(p,tuple(map(int,perm)),v,v@axes,eig/unit,axes,base,classes)


def score_weights(actor,eig,variance):
    if isinstance(actor,dict):
        return field(actor,eig,np.array([variance]))[0][0].T
    if actor=="white":
        return 1./eig,1./eig
    if actor=="square":
        return np.ones_like(eig),np.ones_like(eig)
    if actor=="root":
        return 1./np.sqrt(eig),1./np.sqrt(eig)
    raise ValueError("unknown edit policy")


def search(space,actor,start,order,steps,tenure=2,trace=True):
    """One iteration scores all legal single replacements. No lookahead."""
    p=space.p
    i=np.arange(p)
    state=start.copy()
    row=space.residual(state)
    last=np.full(p,-1,dtype=np.int64)
    log=[]
    best=None
    for iteration in range(steps+1):
        spread=int(row.max()-row.min())
        energy=int(len(row)*(row@row)-row.sum()**2)
        if best is None or energy<best[0]:
            best=(energy,iteration,state.tolist())
        if not spread or iteration==steps:
            break
        if actor=="random":
            scores=order[iteration].astype(np.float64)
        else:
            # The desired residual is zero after projecting off the constant vector.
            x=row@space.axes
            v=max(.25,float(x@x)/len(x))
            alpha,beta=score_weights(actor,space.eig,v)
            delta=space.steps-space.steps[i,state][:,None,:]
            d=delta.reshape(-1,len(x))
            dot=d@(alpha*x)
            dist=np.einsum("ij,ij,j->i",d,d,.5*beta)
            scores=np.rint((dot+dist).reshape(p,p)*1.e7)
        scores[space.classes==space.classes[i,state][:,None]]=np.inf
        scores[last>=iteration]=np.inf
        # Row zero has constant increments, so do not edit it.
        scores[0,:]=np.inf
        mask=(scores==np.min(scores))
        j=int(np.argmax(np.where(mask,order[iteration],-1)))
        a,b=divmod(j,p)
        old=int(state[a])
        check(a>0 and old!=b and last[a]<iteration,"illegal edit")
        row+=space.values[a,b]-space.values[a,old]
        state[a]=b
        last[a]=iteration+tenure
        if trace:
            log.append([energy,a,b])
    check(np.array_equal(space.residual(state),row),"state drift")
    solved=not spread
    if solved:
        check(space.witness(state) is not None,"unsound synthesis")
    return dict(success=solved,iterations=iteration,best=best,final=state.tolist(),path=log)
