"""Export rational search regions and checkpoints separately from the lower proofs."""
from pathlib import Path
from hashlib import sha256
from dataclasses import asdict
import argparse
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from algofoundry.scan_search import read
from algofoundry.signal import Spec,geometry
from algofoundry.section_model import Rule,SCALE
from algofoundry.section_trial import solve
from verification.noise import certificate


EXAMPLES=(("next","forecast-05-10-even","Next reading"),
          ("derivative",None,"Eighth derivative"),
          ("block","block-05-10-even","Three-reading sum"),
          ("stress","block-05-12-unequal","Uneven error bounds"))


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def portable(obj):
    if isinstance(obj,(list,tuple)):
        return all(portable(a) for a in obj)
    if isinstance(obj,dict):
        return all(portable(v) for v in obj.values())
    return type(obj) is not int or abs(obj)<2**53


def export():
    path=ROOT/"results"
    log=read(path/"section-fit/learn-101.json")
    weights={k:log["checkpoints"][k] for k in ("0","512","768")}
    model=read(ROOT/"model/section.json")
    sha=sha256((ROOT/"model/section.safetensors").read_bytes()).hexdigest()
    check(weights["768"]==model["weights"] and sha==model["sha256"],"released tensor mismatch")
    data=dict(freeze=read(path/"section-panel/inputs.json")["seed"],
              sha=sha,models=weights,scale=SCALE.tolist(),cases={},checks={})
    truth={}
    for key,name,title in EXAMPLES:
        if name:
            result=read(path/"section-panel"/(name+".json"))
            cert=read(path/"section-proofs"/(name+".json"))
            spec=Spec(**{k:tuple(v) if isinstance(v,list) else v for k,v in result["spec"].items()})
        else:
            cert=read(ROOT/"examples/precision/derivative.json")
            spec=Spec(8,15)
        certificate(cert)
        g=geometry(spec)
        pts=[list(row) for row,_,_ in g.points]
        if name:
            check(pts==result["geometry"]["vertices"],"demo differs from archived geometry")
        data["cases"][key]=dict(id=name or "derivative-08-15",title=title,
                    spec=asdict(spec),vertices=[list(map(str,z)) for z in pts])
        data["checks"][key]={k:v for k,v in cert.items() if k not in ("numerator","bits")}
        truth[key]={}
        for actor in (*weights,"mrv-span","corner","tail"):
            policy=Rule(weights[actor]) if actor in weights else actor
            run=solve(g,policy)
            if name:
                label=f"learn-{actor}-101" if actor in weights else actor
                check(run==result["methods"][label],"different policy trace")
            check(run["status"]=="success","unresolved demo")
            review=dict(cert,numerator=run["result"]["x"],bits=run["result"]["bits"])
            certificate(review)
            truth[key][actor]=dict(x=run["result"]["x"],bits=run["result"]["bits"],
                order=[a[3] for a in run["trace"] if len(a[2])>1],work=run["work"])
    check(portable(data) and portable(truth),"unsafe integer serialization")
    js=('"use strict";\nconst precisionData='+json.dumps(data,separators=(",",":"))+
        ';\nif(typeof module==="object")module.exports=precisionData;\n')
    return {"demo/precision/data.js":js.encode(),
            "tests/precision.json":(json.dumps(truth,separators=(",",":"),sort_keys=True)+"\n").encode()}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    a=p.parse_args()
    for name,raw in export().items():
        dest=ROOT/name
        if not dest.exists() and a.create:
            with dest.open("xb") as f:
                f.write(raw)
        check(dest.read_bytes()==raw,"stale example "+name)
        print(name,sha256(raw).hexdigest(),len(raw))
