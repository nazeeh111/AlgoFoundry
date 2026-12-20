"""Prospective experiment-selection trial. All estimates are frozen before scoring."""
from collections import Counter
from dataclasses import asdict
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from time import process_time_ns, perf_counter_ns
import argparse
import json
import numpy as np

from .cactus_compiler import cycle_blocks, squares
from .compress import write
from .grow import feature_matrix, predict
from .grow_test import read
from .selector import classify, decode, load, prepare
from .selector_pools import FAMILIES, REGIMES, generate, ordinary, task

KEY = "fb9fef391ac8df1895841f891354f07dbb5621eb"


def fingerprint(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def policies(folder):
    saved = read(folder)
    choices = {}
    for tag in ["learn","repeat","shuffle"]:
        for run in saved[tag]:
            for i, checkpoint in enumerate(run["versions"]):
                if tag!="learn" and i!=3:
                    continue
                code = decode(checkpoint["logits"])
                if code!=tuple(checkpoint["code"]):
                    raise ValueError("incorrect decoding")
                choices[f'{tag}-{i}-{checkpoint["seed"]}'] = code
    if choices["learn-3-101"]!=load():
        raise ValueError("model mismatch")
    choices["discrete"] = tuple(saved["pilot"]["fits"][0])
    return choices


def conditional(graph):
    """Exact integer values. Unlike the selector, use a count for both root states.

    On an odd terminal cycle all picked vertices except possibly the junction
    can participate in an optimum avoiding the junction. The rest is a tree.
    """
    cycles = cycle_blocks(graph)
    removed = set()
    offset = 0
    cuts = {}
    for cycle in cycles:
        junction, = [i for i in cycle if len(graph[i])==3]
        if len(cycle)%2!=1 or removed.intersection(cycle):
            raise ValueError("unexpected terminals")
        removed.update(cycle)
        offset += len(cycle)//2
        neighbor, = graph[junction]-set(cycle)
        cuts[junction] = neighbor
    adj = {i:row-removed for i,row in enumerate(graph) if i not in removed}
    @lru_cache(maxsize=None)
    def tree(u, exclude):
        zero, one = 0,1
        for v in adj[u]:
            if v==exclude:
                continue
            a,b = tree(v,u)
            one += a
            zero += max(a,b)
        return zero,one
    best = offset+max(tree(next(iter(adj)), -1))
    values = [best]*len(graph)
    for u in adj:
        a,b = tree(u,-1)
        if max(a,b)+offset != best:
            raise ValueError("inconsistent conditioning")
        values[u] = b+offset
    for u, v in cuts.items():
        values[u] = tree(v,-1)[0]+offset
    tree.cache_clear()
    return best,values


def parity(spec):
    """Strong analytical baseline with access to the original link list."""
    n = spec["n"]
    degree = [0]*n
    comp = list(range(n+len(spec["cycles"])))
    for u,v,k in spec["links"]:
        if k%2==0:
            degree[u] += 1
            if v<n:
                degree[v] += 1
            s,t = comp[v],comp[u]
            comp = [t if j==s else j for j in comp]
    free = set(comp)-set(comp[n:])
    adj = {u:set() for u in free}
    for i,j,k in spec["links"]:
        a,b = comp[i],comp[j]
        if a!=b and a in free and b in free:
            adj[a].add(b)
            adj[b].add(a)
    # In a perfect matching each leaf must take its only neighbor.
    work = [v for v in adj if len(adj[v])==1]
    while work:
        a = work.pop()
        if a not in adj or not adj[a]:
            continue
        b, = adj.pop(a)
        for x in adj.pop(b)-{a}:
            adj[x].remove(b)
            if len(adj[x])==1:
                work.append(x)
    return degree.count(0), int(bool(adj))


def pretest(spec, programs, ids, meter):
    """Returns predictions only. Does not consult the conditional solver."""
    t = task(spec)
    _, graph = squares(t)
    start = process_time_ns()
    votes, groups = predict(feature_matrix(graph),ids)
    sizes = Counter(groups.tolist())
    classes = len(sizes)
    disagreement = (len(groups)**2-sum(v*v for v in sizes.values()))//2
    profiles = np.packbits(votes.T,axis=1)
    vote_hash = sha256(b"".join(sorted(row.tobytes() for row in profiles))).hexdigest()
    meter["committee"] += process_time_ns()-start
    proposed = np.flatnonzero(votes[0]).tolist()
    start = process_time_ns()
    setup = prepare(graph,proposed)
    initial = programs["learn-3-101"]
    answer = classify(setup,initial)
    meter["selector"] += process_time_ns()-start
    cache = {initial:answer}
    for code in set(programs.values())-{initial}:
        cache[code] = classify(setup,code)
    start = process_time_ns()
    count,exact = parity(spec)
    meter["matching"] += process_time_ns()-start
    measures = dict(uniform=0,largest=len(graph),disagreement=disagreement,
                    distinct=classes*(classes-1)//2,odd_count=count,matching=exact)
    measures.update({tag:max(cache[code]) for tag,code in programs.items()})
    record = dict(spec=spec, matrix_sha256=fingerprint(asdict(t)), actions=len(graph),
                  vote_sha256=vote_hash, proposals=proposed, gates=answer, estimates=measures)
    return record,graph,votes


def chances(pool, name):
    scores = [x["estimates"][name] for x in pool]
    selected = [i for i,w in enumerate(scores) if w==max(scores)]
    return Fraction(sum(pool[i]["success"] for i in selected),len(selected))


def trial(pool, programs, ids, certified, meter):
    prepared = [pretest(spec,programs,ids,meter) for spec in pool]
    report = [x[0] for x in prepared]
    if len({x["actions"] for x in report})!=1 or len({x["vote_sha256"] for x in report})!=1:
        raise ValueError("matched pool condition fails")
    # Every comparator has already made its prediction. Reveal outcomes now.
    for record,graph,votes in prepared:
        start = process_time_ns()
        best,y = conditional(graph)
        meter["label"] += process_time_ns()-start
        mask = np.asarray(y) < best
        perfect = ids[~votes[:,mask].any(axis=1)].tolist()
        if not perfect:
            raise ValueError("lost the exact solution")
        record.update(best=best,forced=y,remaining=len(perfect),winner=perfect[0],
                      success=certified[str(perfect[0])]["exact"])
    probs = {name:str(chances(report,name)) for name in report[0]["estimates"]}
    probs["oracle"] = str(int(any(x["success"] for x in report)))
    return dict(instances=report,chances=probs)


def trees(programs):
    results = []
    errors = Counter()
    for index in range(128):
        graph = ordinary(KEY,index)
        test = [i for i,row in enumerate(graph) if len(row)==2]
        inputs = prepare(graph,test)
        scores = {code:classify(inputs,code) for code in set(programs.values())}
        best,y = conditional(graph)
        bad = [int(y[i]<best) for i in test]
        for name,code in programs.items():
            errors[name] += sum(a!=b for a,b in zip(scores[code],bad,strict=True))
        results.append(dict(adj=[sorted(s) for s in graph],proposals=test,blocked=bad,
                            predicted=scores[programs["learn-3-101"]]))
    return dict(cases=results,count=sum(len(t["proposals"]) for t in results),errors=dict(errors))


def evaluate(folder,dest):
    programs = policies(folder)
    ids = np.asarray(read(Path("results/growth"))["source"]["initial_ids"],dtype=np.int64)
    certs = json.loads(Path("results/grow_test/certificates.json").read_bytes())
    if ids[0]!=1338:
        raise ValueError("wrong student")
    dest.mkdir(parents=True,exist_ok=True)
    meter = Counter()
    records = []
    summary = dict(key=KEY, programs=programs, groups={})
    for regime in REGIMES:
        group = []
        for family in FAMILIES:
            data = []
            for i in range(8):
                row = trial(generate(KEY,family,regime,i),programs,ids,certs,meter)
                row.update(regime=regime,family=family,index=i)
                data.append(row)
            write(dest/(regime+"-"+family+".json"),data)
            group.extend(data)
            print(regime,family, [sum(x["success"] for x in p["instances"]) for p in data],flush=True)
        means = {m:str(sum(Fraction(q["chances"][m]) for q in group)/len(group))
                 for m in group[0]["chances"]}
        print(regime,means,flush=True)
        summary["groups"][regime] = means
        records.extend(group)
    write(dest/"summary.json",summary)
    forest = trees(programs)
    write(dest/"trees.json",forest)
    print("ordinary",forest["count"],forest["errors"],flush=True)
    return dict(matrices=4*len(records),measurements_ns=dict(meter))


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--src",type=Path,default=Path("results/selector"))
    p.add_argument("--out",type=Path,default=Path("build/selector-test"))
    p.add_argument("--timing",type=Path)
    args = p.parse_args()
    start,clock = process_time_ns(),perf_counter_ns()
    m = evaluate(args.src,args.out)
    m.update(cpu_ns=process_time_ns()-start,elapsed_ns=perf_counter_ns()-clock)
    print(m)
    if args.timing:
        write(args.timing,m)
