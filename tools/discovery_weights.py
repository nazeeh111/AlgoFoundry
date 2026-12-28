"""Bind deployed numerical programs to the selected learning updates."""
from hashlib import sha256
from pathlib import Path
import json


ROWS = {
    "correction":("correction/fits/continuous/checkpoint-5",(),"Two-attempt branch and retry scores"),
    "intervention":("intervention/weights",(),"Counterfactual retraining on the changed population"),
    "frontier":("frontier/binary",("stages",-1,"chosen"),"Two 48-dimensional integer beam scores"),
    "remaining":("remaining/rules",(),"Choose a rounding law by remaining decisions"),
    "acquisition":("design/plans/fitted",("weights",),"Rank prospective failure queries"),
    "blend":("blend/stage-5",("model",),"Two fitted nonnegative mixtures of proof facets"),
    "screen":("screen/fits/stage-5-k2",("model",),"Four learned sufficient inequalities"),
    "read-order":("read-order/stage-5",("adaptive",),"Buy forecasts with one conditional branch"),
    "committee":("committee/growing",("stages",-1,"weights"),
                 "Choose one anonymous experiment using support and two-level cost information"),
    "trial-order":("experiment-order/train",("stages",-1,"weights"),
                   "Rank anonymous experiment offers by expected reduction in total certification cost"),
    "centering":("centering/models/conditional",("stages",-1,"weights"),
                 "Select an integer search geometry, origin and displacement"),
}


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def verify(get):
    result = {}
    for name,(where,path,role) in ROWS.items():
        source = f"results/{where}.json"
        weights = "model/"+name+".json"
        new = json.loads(get(source))
        for field in path:
            new = new[field]
        blob = get(weights)
        if name=="acquisition":
            check(len(new)==19,"unexpected acquisition size")
            new = dict(intercept=new[0],coefficients=new[1:],scale=1000000)
        check(json.loads(blob)==new,"frozen export mismatch "+name)
        if name=="committee":
            ledger=get(source)
            record=json.loads(ledger)
            audit=json.loads(get("results/committee/growing-check.json"))
            clock=json.loads(get("results/committee/growing-clock.json"))
            check(sha256(ledger).hexdigest()==audit["source"]==clock["summary"]
                  and record["observations"]==audit["observations"]==
                  "c8d834932d23a650c159f19d8f47f66d70b40758f02479db594d104b57b3da64"
                  and audit["mode"]==record["mode"]=="growing" and "curriculum" not in record
                  and audit["checks"]==319140 and record["unit"]==10000
                  and [t["terms"] for t in audit["stages"]]==[t["weights"] for t in record["stages"]]
                  and [t["episodes"] for t in audit["stages"]]==[18,36,52,68,80,122,164]
                  and audit["stages"][-1]["queries"]==3785,"unverified committee history")
            check(len(new)==7 and all(len(t)==3 and all(type(v) is int for v in t)
                  and 0<=t[0]<=t[1]<26 and t[2]!=0 for t in new)
                  and (json.dumps(new,separators=(",",":"))+"\n").encode()==blob,
                  "noncanonical committee parameters")
        if name=="trial-order":
            audit=json.loads(get("results/experiment-order/clock-check.json"))
            study=json.loads(get("results/experiment-order/study.json"))
            check(len(new)==16 and new==audit["stages"][-1]["weights"] and
                  new==study["experiments"]["registry"]["actors"]["direct-4"] and
                  audit["episode_settings"]==342100530,"wrong priority checkpoint")
        if name=="centering":
            audit = json.loads(get("results/centering/check.json"))
            check(new==audit["training"]["conditional"][-1]["weights"],"full oracle mismatch")
            check(new["unit"]==32768 and new["feature"]=="largest" and new["threshold"]==709674 and
                  new["low"]==["dual",59274] and new["high"]==["incident",17870],"geometry changed")
        if name=="read-order":
            record = json.loads(get("results/teaching-order.json"))["certificate"]
            game = json.loads(get("results/proof-game.json"))["actions"]
            check(record["original"]==new==game[0] and record["switched"]==game[1],"proof game")
        if name=="frontier":
            check(set(new)=={"keep","finish"} and all(len(u)==48 and any(u)
                  and all(type(x) is int for x in u) for u in new.values()),"beam dimensions")
        result[name] = dict(weights=weights,training=source,selection=list(path),
                            sha256=sha256(blob).hexdigest(),role=role)
    return result


if __name__=="__main__":
    def get(name):
        return Path(name).read_bytes()
    inventory=verify(get)
    check(inventory==json.loads(get("model/config.json"))["discovery_models"],"wrong manifest")
    print(json.dumps(inventory,sort_keys=True,indent=2))
