"""Single-threaded numerical comparison. Every proposed filter is checked exactly."""
from pathlib import Path
from hashlib import sha256
from time import process_time,perf_counter
import argparse
import warnings
import numpy as np
import scipy
from scipy.optimize import milp,Bounds,LinearConstraint
from algofoundry.guard_runtime import runtime

from algofoundry.round_space import Request,exchange
from algofoundry.round_exact import polytope
from algofoundry.bit_budget import bounds
from algofoundry.scan_search import read,save
from algofoundry.scan import check

CAP=2048


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def solve(region):
    spec=region.spec
    size=spec.size
    n=len(spec.sites)
    calls=[]
    for a in range(81):
        gain=1<<a
        axes=[bounds(region.points,j,gain) for j in range(size)]
        if any(u>v for u,v in axes):
            continue
        shift=[(u+v)//2 for u,v in axes]
        base=spec.construct(shift,gain)
        smax=(region.limit*gain).__floor__()
        hi=[v-z for (u,v),z in zip(axes,shift)]
        lo=[u-z for (u,v),z in zip(axes,shift)]
        maximum=max(abs(t) for row in (*spec.columns,base,hi,lo,[smax]) for t in row)
        if maximum>2**53:
            return dict(status="numeric input",bits=None,calls=calls)
        H=np.asarray(spec.columns,dtype=float).T
        A=np.block([[H,-np.eye(n)],[-H,-np.eye(n)],[np.zeros((1,size)),np.array([spec.weights])]])
        rhs=np.r_[-np.array(base,dtype=float),base,smax]
        box=Bounds(np.r_[lo,np.zeros(n)],np.r_[hi,[smax//w for w in spec.weights]])
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore","Unrecognized options detected: .*",RuntimeWarning)
            r=milp(c=np.zeros(size+n),integrality=np.r_[np.ones(size),np.zeros(n)],bounds=box,
                   constraints=LinearConstraint(A,-np.inf,rhs),
                   options=dict(node_limit=CAP,threads=1,mip_rel_gap=0.,random_seed=0))
        calls.append(dict(bits=a,status=int(r.status),
                          nodes=int(r.mip_node_count) if r.mip_node_count is not None else None))
        if r.x is not None:
            coords=[int(round(z))+u for z,u in zip(r.x[:size],shift,strict=True)]
            x=spec.construct(coords,gain)
            valid=spec.test(x,gain)<=gain*region.limit
            return dict(status="feasible" if valid else "bad candidate",bits=a if valid else None,
                        attempt=a,calls=calls,coordinates=coords,x=x)
        if r.status!=2:
            return dict(status="inconclusive",bits=None,calls=calls)
    return dict(status="precision cap",bits=None,calls=calls)


def run(panel,out,cost,resume):
    setup=read(panel/"inputs.json")
    check(all(digest(Path(f))==value for f,value in setup["files"].items()),
          "different solver or model")
    pools=runtime()["pools"]
    check(pools and all(p["threads"]==1 for p in pools),"unbounded numerical threads")
    data=dict(seed=setup["seed"],inputs=digest(panel/"inputs.json"),cap=CAP,numpy=np.__version__,
              scipy=scipy.__version__,threads=1,pools=pools,
              cases={k:digest(panel/(k+".json")) for k in setup["cases"]})
    for folder in (out,cost):
        folder.mkdir(parents=True,exist_ok=resume)
        save(folder/"inputs.json",data)
    for key in setup["cases"]:
        f=key+".json"
        if resume and (out/f).exists() and (cost/f).exists():
            check(read(out/f)["ref"]==data["cases"][key],"stale comparator")
            continue
        record=read(panel/f)
        spec=Request.parse(record["spec"])
        cpu,wall=process_time(),perf_counter()
        region=polytope(exchange(spec))
        prepare=process_time()-cpu
        result=solve(region)
        time=dict(cpu=process_time()-cpu,wall=perf_counter()-wall,setup=prepare)
        expected=record["threshold"]["bits"]
        save(out/f,dict(key=key,ref=data["cases"][key],answer=result,expected=expected,
                        match=expected is not None and result["bits"]==expected))
        if not (cost/f).exists():
            save(cost/f,time)
        print(key,result["status"],expected,result["bits"],len(result["calls"]),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--panel",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path,required=True)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
