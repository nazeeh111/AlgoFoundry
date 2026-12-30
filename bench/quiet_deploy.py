"""Exercise accepted programs on actual symbol arrays, including one hard book."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
from time import process_time_ns
import json
import platform
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_game import load
from algofoundry.quiet_rank import as_rule
from algofoundry.routed_quiet import load as universal
from bench.routed_train import pack
from verification.quiet_game import DELTA, read, check, concrete
from verification.quiet_orders import primaries
from verification.quiet_panel import witnesses, positive, ACTIONS

REPORT = Path("results/routed/game-deploy.json")
ROUNDS = 9


def replies(w,ordering):
    return next((DELTA[d] for d in ordering if not positive(w,DELTA[d])),None)


def hard_example(agent,proof):
    """Realize an adaptive lower certificate with one fixed book and order."""
    node = proof["root"]
    count = len(proof["books"])
    leading = []
    def adversarial(w):
        nonlocal node
        if node<count:
            return replies(w,sorted(concrete(proof["books"][node])))
        code,node = next((d,j) for d,j in proof["nodes"][node-count] if not positive(w,DELTA[d]))
        leading.append(code)
        return DELTA[code]
    first = agent.search(adversarial)
    check(first.solved and len(leading)==6 and node<count,"lower witness missing")
    groups = proof["books"][node]
    needed = concrete(groups)
    check(len(set(leading))==6 and set(leading)<=needed,"not a fixed order")
    order = leading+sorted(needed-set(leading))
    same = agent.search(lambda w:replies(w,order))
    check(first==same and len(same.history)==7,"different fixed-order behavior")
    return node,groups,order,same


def no_queries(mask):
    raise ArithmeticError(("unexpected silence question",mask))


def all_four(groups,rule):
    labels = {i:[i] for i in range(1,16)}
    labels.update({-i:g for i,g in enumerate(groups,1)})
    by_mask = defaultdict(list)
    by_mask[0].append(0)
    for symbol,masks in labels.items():
        for mask in masks:
            by_mask[mask].append(symbol)
    calls = 0
    unique = set()
    for sites in product(range(4),repeat=4):
        used = [0]*4
        for j,site in enumerate(sites):
            used[site] |= 1<<j
        for obs in product(*(by_mask[m] for m in used)):
            got = rule.explain(4,obs,0,labels.__getitem__,no_queries)
            check(got.site==sites[0] and got.joins==0,"wrong four-site deployment")
            unique.add(obs)
            calls += 1
    return calls,len(unique)


def instantiate():
    proof = read()[1]
    controllers = {name:load(name) for name in ("trained","frequency","simple")}
    item,groups,order,decision = hard_example(controllers["trained"],proof)
    histories,observations = all_four(groups,decision.rule)
    demo = dict(index=item,groups=groups,order=order,trajectory=decision.history,
                histories=histories,observations=observations)
    older = universal()
    workload = []
    roster = {}
    for i,d,use in primaries():
        if not use:
            continue
        def ask(w):
            return replies(w,d["feedback"])
        policies = {tag:agent.search(ask).rule for tag,agent in controllers.items()}
        proposals = d["runs"][3]
        check(proposals[0]=="solved","expected original solution")
        policies["original"] = as_rule(ACTIONS[proposals[1][-1][0]])
        book = d["book"]
        table,cases = witnesses(book)
        check({DELTA[z] for z in d["feedback"]}==set(cases),"missing deployment condition")
        n = book["key"][1]
        roster[i] = {k:v.terms for k,v in policies.items()}
        for code,row in cases.items():
            before = older.explain(n,row,0,table.__getitem__,no_queries)
            check(before.site==1,"universal answer")
            for name,rule in policies.items():
                got = rule.explain(n,row,0,table.__getitem__,no_queries)
                check(got.site==1 and got.joins==0,("failed deployment",i,name,code))
            excess = row.count(0)
            check(excess in range(3),"ill-formed witness")
            # Add 64-n new events. Each extra event receives a distinct
            # private symbol on a new site. The old disjoint pair persists.
            extended = {**table,**{1<<j:[1<<j] for j in range(n,64)}}
            padded = [*row,*(1<<j for j in range(n,64))]
            wide = policies["trained"].explain(64,padded,0,extended.__getitem__,no_queries)
            check(wide.site==1 and wide.joins==0,"failed extension")
            workload.append((i,n,tuple(row),table,policies["trained"],before.joins))
    digest = sha256(pack([(i,n,row,k) for i,n,row,_,_,k in workload])).hexdigest()
    meta = dict(profile=demo,roster=sha256(pack(roster)).hexdigest(),subjects=len(roster),
                array_digest=digest,arrays=len(workload),joins=sum(v[-1] for v in workload),
                excess=sorted(Counter(row.count(0) for _,_,row,_,_,_ in workload).items()))
    return older,workload,meta


def measure(old,workload):
    times = [[],[]]
    for r in range(ROUNDS):
        for j in (r%2,1-r%2):
            start = process_time_ns()
            for _,n,row,table,new,_ in workload:
                policy = new if j else old
                if policy.select(n,row,0,table.__getitem__,no_queries)!=1:
                    raise ArithmeticError("bad answer")
            times[j].append(process_time_ns()-start)
    return dict(samples=times,python=platform.python_version(),arch=platform.machine())


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record",action="store_true")
    mode.add_argument("--measure",action="store_true")
    args = parser.parse_args()
    if args.record:
        check(not REPORT.exists(),"existing deployment benchmark")
    old,workload,meta = instantiate()
    if args.record or args.measure:
        result = dict(meta=meta,**measure(old,workload))
        if args.record:
            with REPORT.open("xb") as dest:
                dest.write(pack(result))
    else:
        result = json.loads(REPORT.read_bytes())
        check(pack(result["meta"])==pack(meta),"workload drift")
    data = result["samples"]
    check(len(data)==2 and all(len(a)==ROUNDS and all(type(x) is int and x>0 for x in a) for a in data),
          "bad timings")
    print("Hard book",meta["profile"])
    print("Panel",meta["subjects"],"subjects",len(workload),"arrays",meta["excess"],
          "old joins",meta["joins"])
    print("Microseconds per array, universal and specialized",
          *(round(median(v)/len(workload)/1000,3) for v in data))
