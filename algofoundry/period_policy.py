"""Compile the shared network into small integer matrices for each dictionary."""
from ctypes import CDLL,c_int
from pathlib import Path
from time import process_time
from hashlib import sha256
import numpy as np
from .period_search import score_weights,random
from .scan import check

I=np.int64
PRECISION=1<<18
BUCKETS=tuple(range(-2,10))


def peak(x):
    return max(abs(int(x.min(initial=0))),abs(int(x.max(initial=0))))


def work_inputs(space,seed,count,steps):
    p=space.p
    rng=random(seed)
    start=rng.integers(0,p,(count,p),dtype=I)
    ranks=rng.integers(1,p*p,(count,steps),dtype=I)
    ranks[ranks%p==0]+=1
    offset=rng.integers(0,p*p,(count,steps),dtype=I)
    tenure=rng.integers(1,min(6,p-3),(count,steps),dtype=I)
    return start,np.stack((ranks,offset,tenure),axis=2)


def transform(space):
    # Use differences to the last component. Equality is exactly x == 0.
    v=space.values
    p=space.p
    h=p//2
    check(7<=p<=127 and v.shape==(p,p,h) and peak(v)<=4*p,"dictionary size")
    z=h*v-v.sum(axis=2,keepdims=True)
    z=p*z-z.sum(axis=1,keepdims=True)
    check(peak(z)**2*z.size<2**62,"trace range")
    s=int((z*z).sum())
    # Variance = E / (2h trace(C)), where C is the choice covariance
    # and E = h sum_i (x_i-mean(x))^2. Use an exact integer cutoff.
    thresholds=np.array([(2*s*(1<<max(0,j)))//(p**4*h*(1<<max(0,-j)))
                         for j in BUCKETS[:-1]],dtype=I)
    return v[:,:,:-1]-v[:,:,-1:],space.base[:-1]-space.base[-1],thresholds


def compile_model(space,actor):
    d=space.p//2-1
    mats=[]
    if isinstance(actor,str):
        key,_,value=actor.partition(":")
        variant={"random":1,"adaptive":2}.get(key,0)
        if variant:
            key="square"
        penalty=float(value or 1.)
        levels=[0]
    else:
        key,penalty,variant=actor,1.,0
        levels=BUCKETS
    for j in levels:
        alpha,beta=score_weights(key,space.eig,2.**j)
        pair=[]
        for coeff in (alpha,beta*penalty):
            operator=(space.axes*coeff)@space.axes.T
            fixed=np.rint(operator[:d,:d]*PRECISION)
            check(np.isfinite(fixed).all() and np.max(abs(fixed))<2**34,"metric range")
            pair.append(fixed.astype(I))
        mats.append(pair)
    return np.asarray(mats,dtype=I),variant


def library(path=Path("build/period.so")):
    ptr=np.ctypeslib.ndpointer(dtype=I,flags="C_CONTIGUOUS")
    fn=CDLL(str(path.resolve())).period_search
    fn.argtypes=[c_int]*7+[ptr]*7+[c_int,ptr,ptr]
    fn.restype=c_int
    return fn


def budget(space,mats):
    v,base,levels=transform(space)
    p=space.p
    d=p//2-1
    maximum=peak(v)
    x=peak(base)+p*maximum
    bound=4*d*d*maximum*peak(mats)*(x+maximum)
    check(bound<2**62 and 2*(d+1)**2*x*x<2**62,"integer scoring envelope")
    return v,base,levels


def run(fn,space,actor,start,ties,tenure=2):
    p=space.p
    d=p//2-1
    count,steps,q=ties.shape
    check(q==3 and start.shape==(count,p) and start.dtype==ties.dtype==I and
          1<=count<=256 and 1<=steps<=4096 and 0<=tenure<=p-4,"kernel arguments")
    check(0<=ties.min() and ties.max()<=p*p and np.all(ties[:,:,2]<=p-4),"tie values")
    before=process_time()
    mats,variant=compile_model(space,actor)
    v,base,levels=budget(space,mats)
    check(mats.shape==(len(mats),2,d,d) and len(mats) in (1,len(levels)+1),"matrix sizes")
    check(v.shape==(p,p,d) and base.shape==(d,),"problem sizes")
    log=np.full((count,steps+1,4),-1,dtype=I)
    built=process_time()
    matrices=fn(p,d,len(mats),count,steps,tenure,variant,v,base,levels,mats,start,ties,log,len(mats),log,log)
    check(matrices>0 or np.all(log[:,0,0]==0),"no legal move or invalid arguments")
    after=process_time()
    histories=[]
    for row,x in zip(log,start):
        active=row[row[:,0]>=0]
        state=x.copy()
        for step in active[:-1]:
            a,b=divmod(int(step[1]),p)
            state[a]=b
        values=space.residual(state)
        e=int(len(values)*(values@values)-values.sum()**2)
        check(active[-1,0]==e and (not e or len(active)==steps+1),"trace end")
        if not e:
            check(space.witness(state) is not None,"invalid certificate")
        histories.append(dict(path=active.tolist(),final=state.tolist(),success=e==0,
                              minimum=int(active[:,0].min()),iterations=len(active)-1))
    timing=dict(compile=built-before,kernel=after-built,validation=process_time()-after)
    return dict(trials=histories,matrices=matrices,compiled=sha256(mats.tobytes()).hexdigest()),timing
