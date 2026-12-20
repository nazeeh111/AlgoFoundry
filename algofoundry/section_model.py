"""Score legal coefficient choices with shared weights and no policy state."""
from pathlib import Path
import numpy as np
from .scan import check
from .scan_search import read
from .slice_data import describe,FEATURES

D=len(FEATURES)
H=16
SHAPES={"direct":(D,),"matrix":(D,H),"bias":(H,),"out":(H,)}
# Static feature scaling is shared by all checkpoints. No target statistics.
SCALE=np.array([.5,.35,.35,2.,2.,2.,2.,2.,1.,1.,4.,1.,1.,2.,1.,1.,1.,1.])


def encode(w):
    return {k:x.tolist() for k,x in w.items()}


def decode(data):
    check(set(data)==set(SHAPES),"wrong tensor names")
    result={k:np.asarray(data[k],dtype=np.float64) for k in SHAPES}
    check(all(x.shape==SHAPES[k] and np.isfinite(x).all() for k,x in result.items()),
          "weight shape or value")
    return result


def evaluate(w,x):
    z=np.tanh(x@w["matrix"]+w["bias"])
    return x@w["direct"]+z@w["out"],z


def derivatives(w,x,z,dscore):
    hidden=(dscore[:,None]*w["out"])*(1-z*z)
    return {"matrix":x.T@hidden,"bias":hidden.sum(axis=0),
            "out":z.T@dscore,"direct":x.T@dscore}


def scaled(values,blind=False):
    a=np.asarray(values,dtype=np.float64)*SCALE
    if blind:
        a[...,12]=0
        a[...,16:]=0
    return a


class Rule:
    def __init__(self,weights,blind=False):
        self.w=decode(weights)
        self.blind=blind

    @classmethod
    def load(cls,path=Path("model/section.json")):
        data=read(path)
        check(data["features"]==list(FEATURES),"unexpected features")
        return cls(data["weights"],data.get("blind",False))

    def __call__(self,points,axes,gain):
        x=scaled(describe(points,axes,gain),self.blind)
        score,_=evaluate(self.w,x)
        check(np.isfinite(score).all(),"nonfinite selection")
        return axes[int(np.argmax(np.rint(score*1.e7)))]
