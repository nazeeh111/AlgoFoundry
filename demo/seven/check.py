"""Compare the bundled JS game with Python using all real histories and states."""
from itertools import product
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from algofoundry.quiet_game import load
from verification.quiet_game import concrete, DELTA, read, check


def main():
    result = json.loads(subprocess.check_output(["node",str(HERE/"check.cjs"),"--json"]))
    book = json.loads((ROOT/"results/routed/game-deploy.json").read_bytes())["meta"]["profile"]
    check(book["groups"]==read()[1]["books"][book["index"]],"bad instrument")
    check(set(book["order"])==concrete(book["groups"]),"comparison coverage")
    options = {i:[i] for i in range(16)}
    flags = {}
    for label,causes in enumerate([[i] for i in range(16)]+book["groups"]):
        flags[label] = [any(m%2==p and m.bit_count()==k for m in causes) for k in range(1,4) for p in (1,0)]
        if label>=16:
            for m in causes:
                options[m].append(label)
    events = []
    truth = {}
    for route in product(range(4),repeat=4):
        masks = [sum(1<<i for i,z in enumerate(route) if z==j) for j in range(4)]
        for obs in product(*(options[m] for m in masks)):
            check(truth.setdefault(obs,route[0])==route[0],"contradictory observation")
            events.append((route[0],obs))
    check((len(events),len(truth))==(2812,2752),"instrument changed")
    totals,states,edges = {},0,0
    for name,data in result.items():
        model = load(name)
        seen = set()
        for key,program,correct,failed in data["steps"]:
            state = int(key,16)
            seen.add(state)
            check(model.policy[state][1]==tuple(program),"wrong weights")
            w = tuple(program)
            def score(d):
                return sum(x*y for x,y in zip(w,d,strict=True))
            if w not in totals:
                values = {i:score(v) for i,v in flags.items()}
                totals[w] = sum(all(k==site or y==0 or values[y]<values[obs[site]]
                                    for k,y in enumerate(obs)) for site,obs in events)
            check(totals[w]==correct,"displayed success count")
            check([d for d in book["order"] if score(DELTA[d])<=0]==failed,"wrong failures")
            for d in failed:
                check(state&model.masks[d] in model.policy,"unknown child")
            edges += len(failed)
        check(all(s&model.masks[d] in seen for s in seen for d in book["order"]
                  if sum(a*b for a,b in zip(model.policy[s][1],DELTA[d]))<=0),"missing transition")
        states += len(seen)
    check(set(result)=={"trained","frequency","simple"} and states==296,"missing states")
    print("Cross-checked",states,"states",edges,"reply choices",len(totals),"different programs")
    print(len(events),"histories",len(truth),"distinct observations",len(book["order"]),"requirements")


if __name__=="__main__":
    main()
