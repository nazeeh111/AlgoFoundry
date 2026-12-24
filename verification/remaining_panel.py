"""Rebuild 1,440 predictions without importing the policy or optimizer."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from fractions import Fraction as F
import argparse
import json
import runpy
import numpy as np
from safetensors.numpy import load

HERE = Path(__file__).parent
older = runpy.run_path(str(HERE/"marginal_panel.py"))
proof = runpy.run_path(str(HERE/"remaining.py"))
read,check = proof["read"],proof["check"]


def reproduce(model,obs,leaves):
    trace = ()
    near_limit = F(5,10**7)
    while trace not in leaves:
        physical = obs[trace][0]
        data = np.rint(physical*10**7).astype(np.int64)
        check(data.min()>=0 and np.array_equal(physical,data/10**7),"observation rounding")
        i = len(trace)
        mode = model["mode"]
        left = (len(leaves).bit_length()-1)-i
        group = int(mode!="constant" and (left if mode=="remaining" else i)>model["cut"])
        advantage = proof["advantage"](data.tolist(),model["laws"][group])
        trace += (int(advantage>near_limit),)
    coords,cost,good = leaves[trace]
    return dict(coords=coords,choices=list(trace),cost=cost,success=good)


def baseline_parameters(root,model):
    # Validate the actual binary copy against both the export and the
    # last checkpoint. This reader never imports algofoundry.
    raw=(model/"marginal.safetensors").read_bytes()
    meta=read(model/"marginal.json")
    fit=read(root/"marginal-fit/learn-101.json")
    params=load(raw)
    check(sha256(raw).hexdigest()==meta["sha256"] and fit["seed"]==101 and
          {k:v.tolist() for k,v in params.items()}==meta["weights"]==fit["checkpoints"]["288"],
          "wrong trained baseline")
    slopes=np.logaddexp(0,params["program"])
    weights=np.exp(params["mass"]-max(params["mass"]))
    return slopes,weights/weights.sum()


def baseline_path(params,observations,leaves):
    slopes,weights=params
    path=()
    while path not in leaves:
        x=observations[path][0]
        # Compute the two expected absolute costs from the tensor values.
        values=[]
        for row in x:
            delta=np.maximum(0,row[:,2:]@slopes-row[:,0:1])
            values.append((row[:,1]+delta@weights).sum())
        path+=(int(round(float(values[0]-values[1]),6)>0),)
    return path


def audit(root,model=Path("model")):
    params=baseline_parameters(root,model)
    prior = root/"marginal-panel"
    table = read(root/"remaining-panel.json")
    stages = read(root/"remaining/stages.json")
    early = stages[-1]["policy"]["laws"][1]
    late = stages[-1]["policy"]["laws"][0]
    policies = {f"stage-{j}":row["policy"] for j,row in enumerate(stages,1)}
    policies["swap"] = dict(stages[-1]["policy"],laws=[early,late])
    policies["early"] = dict(mode="constant",laws=[early])
    policies["late"] = dict(mode="constant",laws=[late])
    policies["short"] = read(root/"remaining-limit.json")["short"]
    groups = {k:Counter() for k in (*policies,"previous")}
    selected = {t["source"] for t in stages}
    names = set(read(prior/"inputs.json")["cases"])
    check(len(names)==180 and set(table["inputs"])==set(table["results"])==names,"missing input")
    total = checked = 0
    for key in sorted(names):
        file = prior/(key+".json")
        check(table["inputs"][key]==sha256(file.read_bytes()).hexdigest(),"input substitution")
        d = read(file)
        doc = d["reference"]["proof"]
        check(proof["signals"]["verify"](doc)==d["proof_nodes"],"reference proof")
        observations,leaves = older["expand"](doc,older["start"](doc))
        total += len(leaves)
        saved = d["actors"]["learn-288-101"]
        path = baseline_path(params,observations,leaves)
        check(path==tuple(saved["choices"]),"wrong baseline choices on "+key)
        check(leaves[path]==(saved["coords"],saved["cost"],saved["success"]),"old path")
        expected = {"previous":saved}
        for k,m in policies.items():
            expected[k]=reproduce(m,observations,leaves)
        check(expected==table["results"][key],"replay differs on "+key)
        for k,item in expected.items():
            won = item["success"]
            groups[k].update({doc["spec"]["family"]:int(won),
                              "gain":int(won and not saved["success"]),
                              "loss":int(saved["success"] and not won),
                              "teaching":int(won and key in selected)})
            checked += 1
    check(groups==table["summary"],"incorrect reported effects")
    return dict(total=total,checked=checked,outcomes={k:dict(v) for k,v in groups.items()})


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--model",type=Path,default=Path("model"))
    p.add_argument("--out",type=Path)
    ns = p.parse_args()
    result = audit(ns.root,ns.model)
    if ns.out:
        ns.out.parent.mkdir(exist_ok=True,parents=True)
        content=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode()
        if ns.out.exists():
            check(ns.out.read_bytes()==content,"existing result differs")
        else:
            with ns.out.open("xb") as f:
                f.write(content)
    print(result)
