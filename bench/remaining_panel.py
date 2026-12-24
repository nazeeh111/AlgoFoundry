"""Retrospective portability check for a schedule extracted from three known cases."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import monotonic,process_time
import argparse
from algofoundry.scan import check
from algofoundry.scan_search import read,save
from algofoundry.remaining import prepare,trial
from algofoundry.marginal_trial import play,test
from algofoundry.predict import actor
from algofoundry.prediction import Prediction
from verification.prediction import verify


def policies(steps,proof):
    trained = steps[-1]["policy"]
    last,first = trained["laws"]
    def stationary(w):
        return dict(mode="constant",cut=None,laws=[w])
    return {**{f"stage-{i}":q["policy"] for i,q in enumerate(steps,1)},
            "early":stationary(first),"late":stationary(last),
            "swap":dict(trained,laws=[first,last]),"short":proof["short"]}


def run(panel,source,proof,out,cost=None):
    start = process_time(),monotonic()
    training = read(source)
    methods = policies(training,read(proof))
    primary = actor()
    exposed = {row["source"] for row in training}
    totals = {name:Counter() for name in (*methods,"previous")}
    times = {name:0. for name in (*methods,"previous","setup")}
    inputs = {}
    cases = {}
    for count,key in enumerate(sorted(read(panel/"inputs.json")["cases"]),1):
        path = panel/(key+".json")
        inputs[key] = sha256(path.read_bytes()).hexdigest()
        data = read(path)
        cert = data["reference"]["proof"]
        check(cert["spec"]==data["spec"] and verify(cert)==data["proof_nodes"],"reference")
        t = process_time()
        context = prepare(Prediction.parse(data["spec"]),cert["bits"])
        opt,C,schedule,sensors = context
        times["setup"] += process_time()-t
        t = process_time()
        coords,choices = play(schedule,sensors,primary)
        previous = test(opt,C,coords,choices)
        times["previous"] += process_time()-t
        check(previous==data["actors"]["learn-288-101"],"deployed actor mismatch")
        rows = {"previous":previous}
        for name,policy in methods.items():
            t = process_time()
            rows[name] = trial(context,policy)[0]
            times[name] += process_time()-t
        for name,row in rows.items():
            good = int(row["success"])
            totals[name].update({opt.spec.family:good,"teaching":int(key in exposed)*good,
                    "gain":int(good and not previous["success"]),
                    "loss":int(not good and previous["success"])})
        cases[key] = rows
        if count%30==0:
            print(count,dict(totals["stage-3"]),flush=True)
    check(len(cases)==180 and totals["previous"]["cycle"]==57 and
          totals["previous"]["surface"]==75 and totals["stage-3"]["teaching"]==3,"incomplete")
    report = dict(inputs=inputs,results=cases,summary=totals)
    out.parent.mkdir(parents=True,exist_ok=True)
    save(out,report)
    if cost:
        save(cost,dict(cpu=process_time()-start[0],wall=monotonic()-start[1],methods=times))
    print(totals,flush=True)


if __name__=="__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--panel",type=Path,default=Path("results/marginal-panel"))
    arg.add_argument("--source",type=Path,default=Path("results/remaining/stages.json"))
    arg.add_argument("--proof",type=Path,default=Path("results/remaining-limit.json"))
    arg.add_argument("--out",type=Path,required=True)
    arg.add_argument("--cost",type=Path)
    run(**vars(arg.parse_args()))
