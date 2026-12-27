"""Independent reader for the held-out line and moment experiment.

Accept only the announced order of tasks. Reconstruct the physical
operators, precision certificates, controller scores, searches and
access charges. The separately pinned Qwen weights are required only
when regenerating the language scores. This reader starts at the logits.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import runpy

HERE = Path(__file__).parent
ops = runpy.run_path(str(HERE/"instruments.py"))
guide = runpy.run_path(str(HERE/"center_fit.py"))
c = guide["c"]
reader = c["s"]
field,f = reader["v"],reader["f"]
check,read,token,raw = [c[k] for k in ("check","read","token","raw")]
BASE = Path("results/centering")
UNIT = 32768


def registry():
    stages = read(BASE/"models/conditional.json")["stages"]
    check([r["n"] for r in stages]==[216,432,624,816],"training stages")
    guides = dict(zip(("after-216","after-432","after-624","learned"),
                      [s["weights"] for s in stages],strict=True))
    target = guides["learned"]
    check(target==read("model/centering.json"),"released checkpoint")
    for mode in ("fixed","dual","incident","opposite","permuted"):
        guides[mode] = read(BASE/"models"/(mode+".json"))["stages"][-1]["weights"]
    guides["witness"] = read(BASE/"witness.json")["weights"]
    guides["swap"] = dict(target,low=target["high"],high=target["low"])
    def add(tag,choice):
        guides[tag] = dict(feature=None,threshold=None,low=choice,high=choice,unit=UNIT)
    add("low-only",target["low"])
    add("high-only",target["high"])
    for tag,z in zip(("vertex","half","centroid","double"),(0,16384,32768,65536),strict=True):
        add(tag,["incident",z])
    add("dual-one",["dual",32768])
    return guides


def replay_memory():
    traces = read(BASE/"traces.json")
    fit = read(BASE/"models/conditional.json")
    check(token(traces)==fit["traces"] and len(traces)==816,"memory")
    costs = [{i:True for i in range(len(t["coords"]))} for t in traces]
    for period in fit["stages"]:
        for update in period["trace"]:
            for i,j,v in update["asks"]:
                costs[i][j] = bool(v)
    def predict(x):
        distances = [(sum((z-x[k])**2 for k,z in record["features"].items()),i)
                     for i,record in enumerate(traces)]
        ids = [v for d,v in sorted(distances)[:7]]
        rows = [traces[i] for i in ids]
        labels = [costs[i] for i in ids]
        optimum = guide["cheapest"](rows,[r["features"] for r in rows],labels,"fixed")
        return ids,optimum["weights"]
    return predict


def choose_path(templates,tick):
    """Rebuild one beam at one setting from rational affine projections."""
    axes,pivots,terms = templates
    n = len(axes)
    def value(coeff,path):
        a,b = c["line"](coeff,path)
        return a+b*tick
    def current(j,path):
        v,d = pivots[j]
        return F(value(v,path),d)
    live = {"":()}
    expanded = 0
    for j in range(n-1):
        scores = []
        for key,path in live.items():
            expanded += 1
            m = current(j,path)
            first = round(m)
            second = 1+2*m.__floor__()-first
            for digit,q in enumerate((first,second)):
                prefix = (*path,q)
                end = round(current(j+1,prefix))
                price = sum(abs(value(row,(*prefix,end))) for row in terms[j])
                scores.append((price,key+str(digit),prefix,end))
        leaders = sorted(scores)[:2]
        live = {label:path for _,label,path,_ in leaders}
    check(expanded==2*n-3,"expansion count")
    ordered = []
    for _,path,values,end in leaders:
        actions = (*values,end)
        coords = [actions[axes.index(i)] for i in range(n)]
        ordered.append((path,coords))
    return ordered


def evaluate_guide(doc,system,actions):
    g = 1<<doc["bits"]
    cap = g*F(doc["real"])*(1+F(doc["spec"]["tolerance"]))
    b = system[2]
    H = list(zip(*system[3]))
    steps = []
    for path,z in actions:
        row = [g*y+f["dot"](r,z) for r,y in zip(H,b,strict=True)]
        cost = ops["physical"](doc["spec"],system,doc["bits"],row)
        success = cost<=cap
        steps.append(dict(path=path,coords=z,row=row,cost=cost,success=success))
        if success:
            break
    return dict(prefixes=2*len(H[0])-3,distinct=len(steps),trials=steps)


def compare(record,doc,guides,mem,legacy,policies,priors,rankers,seed):
    system = ops["system"](doc["spec"])
    world = c["marg"]["start"](doc,system)
    obj = f["Replay"](dict(doc,spec=dict(doc["spec"],size=len(system[3]))),world=world)
    features = c["descriptor"](world[5])
    templates = {k:c["templates"](doc,world,k) for k in c["MODES"]}
    cache = {}
    ids,w = mem(features)
    augmented = dict(guides,neighbors=w)
    actor = f["Independent"](obj)
    key = record["key"]
    for tag,run in record["runs"].items():
        if tag in augmented:
            model = augmented[tag]
            split = model["feature"]
            selected = model["low"] if not split or features[split]<=model["threshold"] else model["high"]
            geometry,t = selected
            if (geometry,t) not in cache:
                choices = choose_path(templates[geometry],t)
                cache[geometry,t] = evaluate_guide(doc,system,choices)
            expect = cache[geometry,t]
            if tag=="neighbors":
                expect = dict(expect,neighbors=ids,weights=w)
            check(raw(run)==raw(expect),"guide mismatch on "+key+"/"+tag)
        elif tag in reader["PRIOR"]:
            field["replay"](obj,tag,run,priors,legacy,seed,key,policies)
        else:
            if tag in rankers:
                log = f["Book"](actor,key)
                paths = [f["path"](j) for j in f["walk"](log,rankers[tag])]
                check(len(log.visited)==2*obj.h-1,"incomplete ranking path")
            else:
                paths = reader["fixed"](obj,int(tag[-2:]))
            check(raw(run["trials"])==raw(field["history"](obj,paths)),"search "+tag+"/"+key)
            field["work"](obj,run,True)
    return obj


def hardware(system):
    return tuple(sorted(tuple(z[:len(system[1])]) for z in system[3]))


def development():
    prior = set()
    for key in guide["known_keys"]():
        _,system = c["proof"](key)
        prior.add(hardware(system))
    return prior


def validate(seed,reference,ref_time,root,timing,language=None,language_time=None):
    tiny = seed=="geometry-fixture"
    names = list(ops["keys"](tiny))
    n = 24 if tiny else 960
    check(len(names)==len(set(names))==n and (tiny or (len(seed)==40 and
          all(q in "0123456789abcdef" for q in seed))),"seed or count")
    tasks = read(reference/"inputs.json")
    check(tasks["seed"]==seed and len(tasks["tasks"])==n,"source order")
    guides = registry()
    tags = [*guides,"neighbors","frontier","frontier-initial",*reader["PRIOR"]]
    tags.extend("beam-%02d"%i for i in range(18))
    manifest = dict(seed=seed,statements=token(tasks["tasks"]),agents=tags,weights=guides,
                    k=7,language=reader["LANGUAGE"],order=names)
    actors,tm = reader["pull"](root,timing,".","actors")
    check(actors==manifest,"policy list or weights")
    reader["timer"](tm["load"])
    marker = token(manifest)
    memory = replay_memory()
    ranks = {"frontier":read("model/frontier.json"),"frontier-initial":f["INIT"]}
    priors,weights = field["model_prior"](),field["weights"]()
    prior = field["np"].asarray(read("results/field-memory.json"),dtype=field["np"].int64)
    check(prior.shape==(1423,20),"legacy observations")
    for directory,expected in ((reference/"reference",names),(ref_time/"reference",names),
                               (root/"local",names),(timing/"local",names)):
        check({q.stem for q in directory.glob("*.json")}==set(expected),"registry "+str(directory))
    # Look for the same unordered physical rows, even across family names.
    seen = development()
    if not tiny:
        for name in ops["keys"](True):
            seen.add(hardware(ops["system"](ops["regenerate"]("geometry-fixture",name))))
    instruments = set()
    total = Counter(proposals=0,expansions=0,tasks=0,prior_hardware=0,nodes=0)
    selected = [k for k in names if k.split("-")[-2]=="0"]
    subset = {}
    language_hashes = []
    if language:
        check(language_time is not None,"missing frozen clock path")
        expected = {f"{i:03}" for i in range(len(selected)//12)}
        for path in language,language_time:
            check({j.stem for j in (path/"language").glob("*.json")}==expected,"partial frozen test")
        for i in range(0,len(selected),12):
            group,tm = reader["pull"](language,language_time,"language","%03d"%(i//12))
            check(set(group)==set(selected[i:i+12]),"language subset")
            for t in ("setup","inference"):
                reader["timer"](tm[t])
            rows = [r for h in group.values() for r in h["branch"]+h["repair"]]
            check(tm["prompts"]==2*len(rows) and tm["padded"]>=tm["tokens"]==
                  sum(sum(u["tokens"]) for u in rows),"language charges")
            subset.update(group)
            language_hashes.append(token(group))
    hashes = []
    for i,(key,r) in enumerate(zip(names,tasks["tasks"],strict=True),1):
        proof,costs = reader["pull"](reference,ref_time,"reference",key)
        for kind in ("setup","solve","verify"):
            reader["timer"](costs[kind])
        doc = proof["proof"]
        check(doc["spec"]==ops["regenerate"](seed,key) and proof["key"]==key,"input "+key)
        check(r==dict(key=key,spec=doc["spec"],bits=doc["bits"]),"label leakage")
        devices = hardware(ops["system"](doc["spec"]))
        instruments.add(devices)
        total["prior_hardware"] += int(devices in seen)
        nodes = ops["verify"](doc)
        check(nodes==proof["nodes"],"exclusion count")
        logs,tm = reader["pull"](root,timing,"local",key)
        check(logs["registry"]==marker and logs["key"]==key
              and set(logs["runs"])==set(tags)==set(tm["agents"]),"actor completeness")
        for t in (tm["base"],*tm["agents"].values()):
            reader["timer"](t)
        obj = compare(logs,doc,guides,memory,prior,weights,priors,ranks,seed)
        total.update(tasks=1,nodes=nodes,
                     proposals=sum(len(z["trials"]) for z in logs["runs"].values()),
                     expansions=sum(z["prefixes"] for z in logs["runs"].values()))
        if key in subset:
            frozen = subset[key]
            total.update(frozen=1,frozen_proposals=len(frozen["trials"]),
                         frozen_prompts=2*field["check_frozen"](obj,frozen))
        hashes.append([token(proof),token(logs)])
        if i%24==0:
            print("audited",i,flush=True)
    check(total["prior_hardware"]==0,"previously exposed hardware")
    check(len({token(r["spec"]) for r in tasks["tasks"]})==n,"duplicate input")
    check(len(instruments)*3==n,"overlapping physical probes")
    total.update(instruments=len(instruments))
    return dict(seed=seed,totals=total,actors=len(tags),registry=marker,
                records=token(hashes),frozen=token(language_hashes) if language else None)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for key in ("reference","ref-time","root","timing","language","language-time","out"):
        p.add_argument("--"+key,type=Path,required=not key.startswith("language"))
    p.add_argument("--seed",required=True)
    args = vars(p.parse_args())
    dest = args.pop("out")
    report = validate(**args)
    with dest.open("xb") as store:
        store.write(raw(report))
    print(report["totals"],flush=True)
