"""HiGHS comparator on the same dyadic coefficient boxes as exact slicing.

Never use a floating-point MIP status as the certificate of a minimum.
A rounded numerator must pass the exact polynomial and noise checks.
"""
import argparse
from pathlib import Path
from time import process_time,perf_counter
import warnings
import scipy
from scipy.optimize import milp,LinearConstraint,Bounds
import numpy as np
from algofoundry.signal import geometry,materialize,Spec,check_signal
from algofoundry.bit_budget import bounds
from algofoundry.scan_search import save,read
from algofoundry.scan import check

CAP=2048


def program(g,gain):
    spec=g.spec
    s=spec.size
    n=spec.n+1
    limits=np.array([bounds(g.points,j,gain) for j in range(s)],dtype=np.int64)
    if np.any(limits[:,0]>limits[:,1]):
        return None
    # Translate the box by an integral midpoint to keep residuals small.
    shift=limits[:,0]+(limits[:,1]-limits[:,0])//2
    base=np.array(materialize(spec,"center",shift.tolist(),gain),dtype=float)
    columns=np.array([materialize(spec,"center",[int(i==j) for j in range(s)],0)
                      for i in range(s)],dtype=float).T
    budget=int(g.limit*gain)
    linear=np.block([[columns,-np.eye(n)],[-columns,-np.eye(n)],
                     [np.zeros((1,s)),np.asarray([spec.weights])]])
    rhs=np.r_[-base,base,float(budget)]
    lo=np.r_[limits[:,0]-shift,np.zeros(n)]
    hi=np.r_[limits[:,1]-shift,np.asarray([budget//w for w in spec.weights])]
    check(np.max(abs(rhs))<=2**53 and np.max(abs(linear))<1.e14 and
          max(np.max(abs(lo)),np.max(abs(hi)))<=2**53,"inexact MIP input")
    return dict(c=np.zeros(n+s),bounds=Bounds(lo,hi),integrality=np.r_[np.ones(s),np.zeros(n)],
                constraints=LinearConstraint(linear,-np.inf,rhs),
                options=dict(node_limit=CAP,mip_rel_gap=0.,threads=1,random_seed=0)),shift


def solve(g,cap_bits=64):
    calls=[]
    for bits in range(cap_bits+1):
        gain=1<<bits
        desc=program(g,gain)
        if desc is None:
            continue
        request,shift=desc
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore","Unrecognized options detected: .*",RuntimeWarning)
            res=milp(**request)
        calls.append(dict(bits=bits,status=int(res.status),
                          nodes=None if res.mip_node_count is None else int(res.mip_node_count)))
        if res.x is not None:
            coords=(np.rint(res.x[:len(shift)]).astype(np.int64)+shift).tolist()
            x=materialize(g.spec,"center",coords,gain)
            try:
                check_signal(g.spec,x,gain,g.limit)
            except ValueError:
                return dict(calls=calls,reason="rounded solution failed",bits=None)
            return dict(calls=calls,reason="feasible",bits=bits,numerator=x)
        if res.status!=2:
            return dict(calls=calls,reason="inconclusive",bits=None)
    return dict(calls=calls,reason="bit limit",bits=None)


def run(folder,out,clocks,resume):
    inputs=read(folder/"inputs.json")
    for path in (out,clocks):
        path.mkdir(parents=True,exist_ok=resume)
    save(out/"setup.json",dict(scipy=scipy.__version__,numpy=np.__version__,
                               nodes=CAP,threads=1,seed=inputs["seed"]))
    for name in inputs["cases"]:
        path=name+".json"
        if resume and (out/path).exists() and (clocks/path).exists():
            continue
        task=read(folder/path)
        spec=Spec(**{k:tuple(v) if isinstance(v,list) else v for k,v in task["spec"].items()})
        started,clock=process_time(),perf_counter()
        data=geometry(spec)
        prep=process_time()-started
        answer=solve(data)
        save(clocks/path,dict(cpu=process_time()-started,elapsed=perf_counter()-clock,geometry=prep))
        save(out/path,dict(answer=answer,expected=task["bits"],match=task["bits"]==answer["bits"]))
        print(name,answer["reason"],answer["bits"],task["bits"],len(answer["calls"]),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("results/section-panel"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--clocks",type=Path,required=True)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
