"""A small sign-equivariant network proposes a separating inequality.

Only exact integer checks can prune a branch. A prediction by itself
has no authority over the feasible set.
"""
from pathlib import Path
import json
import numpy as np
from .scan import check
from .scan_bound import tests

DIM=6
WIDTH=24
SCALE=255
SHAPES={"direct":(DIM,DIM),"in":(DIM,WIDTH),"out":(WIDTH,DIM),"gate":(DIM,WIDTH)}


def encode(model):
    return {key:x.tolist() for key,x in model.items()}


def decode(data):
    check(set(data)==set(SHAPES),"unexpected arrays")
    w={name:np.asarray(data[name],dtype=np.float64) for name in SHAPES}
    check(all(w[name].shape==shape and np.isfinite(w[name]).all() for name,shape in SHAPES.items()),
          "invalid network")
    return w


def read(path=Path("model/guard.json")):
    return decode(json.loads(path.read_bytes())["weights"])


def forward(w,x,depth):
    mask=np.arange(DIM)[None,:]<depth[:,None]
    h=np.tanh(x@w["in"])
    g=np.tanh(w["gate"][depth-1])
    y=x@w["direct"]+(h*(1.+g))@w["out"]
    return y*mask,(mask,h,g)


def backward(w,x,depth,cache,error):
    mask,h,g=cache
    err=error*mask
    signal=err@w["out"].T
    grad=np.zeros_like(w["gate"])
    np.add.at(grad,depth-1,signal*h*(1.-g*g))
    return {"direct":x.T@err,"in":x.T@(signal*(1.+g)*(1.-h*h)),
            "out":(h*(1.+g)).T@err,"gate":grad}


def quantize(proposals):
    # One signed direction, with fixed integer precision and no search.
    check(np.isfinite(proposals).all(),"nonfinite proposal")
    norm=np.maximum(1.e-15,np.max(np.abs(proposals),axis=1,keepdims=True))
    return np.rint(proposals*(SCALE/norm)).astype(np.int64)


def propose(model,values):
    d=values.shape[1]
    check(2<=d<=DIM,"unsupported prefix")
    padded=np.pad(values,((0,0),(0,DIM-d)))
    raw,_=forward(model,padded,np.full(len(values),d,dtype=np.int64))
    return quantize(raw[:,:d])


def grid(r,d):
    check(1<=r<=30 and 1<=d<=DIM,"grid bounds")
    return np.asarray([[w*r**(d-j-1) for w in row] for j,row in enumerate(tests(d-1,r))],
                      dtype=np.int64)


def decide(weights,values,points,mass):
    """Both values and columns of points have one common denominator.

    The caller forms the two integer tables by clearing r^(d-1).
    Check a magnitude envelope before using signed 64-bit matrix operations.
    """
    check(type(mass) is int and 1<=mass<=2**25,"mass budget")
    n,d=weights.shape
    check(weights.dtype==values.dtype==points.dtype==np.int64 and values.shape==(n,d) and
          1<=d<=DIM and points.shape[0]==d,"integer projection interface")
    if not n:
        return np.empty(0,dtype=bool)
    # Checking min and max separately avoids abs(INT64_MIN).
    def peak(a):
        return max(abs(int(a.min())),abs(int(a.max())))
    check(peak(weights)<=SCALE and d*SCALE*max(peak(values),peak(points)*mass)<2**63,
          "insufficient integer precision")
    lhs=np.abs(np.sum(values*weights,axis=1,dtype=np.int64))
    rhs=mass*np.max(np.abs(weights@points),axis=1)
    return lhs>rhs
