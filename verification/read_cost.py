"""Rebuild exact prices and verifier work independently of the timing code.

Each query starts from expanded parents. The primary reader for each
measurement study separately checks the rational accuracy of its store.
This audit uses those observed readings, regenerates every integer price,
and verifies every charge and every abstention under the full library.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import isfinite
from pathlib import Path
import runpy
from statistics import median

report = runpy.run_path(str(Path(__file__).with_name("signed_results.py")))
read,raw,check = [report[k] for k in ("read","raw","check")]
fields = report["reader"]["control"]
signed = report["controller"]
tools = report["lib"]
dot = fields["dot"]
ROOT = Path("results")
ACTORS = ("original","refit","fixed","scalar","batch")


def prices(task):
    """Recover exact coordinates with rational conditional projections."""
    base,H,w,_,_,_,initial,_,_,steps,_ = task.world
    x = [None]*len(steps)
    def descend(k,state):
        j,unfixed,shift,*_ = steps[k]
        center = state[j]
        x[j] = y = round(center)
        if k==task.h:
            yield sum(abs(task.C*b+dot(h,x))*cost for h,b,cost in zip(H,base,w,strict=True))
            return
        for candidate in (y,y+(1 if center>=y else -1)):
            x[j] = candidate
            yield from descend(k+1,{a:state[a]+shift[a]*(candidate-center) for a in unfixed})
    return list(descend(0,initial))


def load(key):
    name = key+".json"
    if key.split("-")[0] in ("heat","aperture"):
        old = read(ROOT/"fields"/"cases"/name)
        doc = dict(old["reference"],spec=old["spec"])
        task = fields["geometry"](doc)
        stored = read(ROOT/"read-transfer"/name)["stored"]
    else:
        doc = read(ROOT/"signed"/"reference"/name)["proof"]
        task = signed["case"](doc)
        stored = read(ROOT/"signed-reads"/"cases"/name)["store"]
    return task,doc,stored


def elapsed(t):
    check(set(t)=={"cpu","wall"} and all(isfinite(x) and x>=0 for x in t.values()),"time")
    return t["cpu"]


def verify(data,keys):
    a,b = read(ROOT/"proof-game.json")["actions"]
    methods = dict(original=a,refit=b,fixed=read(ROOT/"read-order"/"stage-5.json")["static"])
    library = tools["Library"](read(ROOT/"program-map.json")["rules"])
    @lru_cache(maxsize=None)
    def timing(path):
        # Rank tests by last required address, then index in the menu.
        rank = {j:i+1 for i,j in enumerate(path)}
        finish = [max(rank[j] for j in range(12) if mask>>j&1) for mask in library.support]
        priority = sorted(range(len(finish)),key=lambda k:(finish[k],k))
        out = [None]*len(finish)
        for t,j in enumerate(priority,1):
            out[j] = finish[j],t
        return out
    groups = {}
    for number,key in enumerate(keys,1):
        case,doc,stored = load(key)
        bill = read(data/(key+".json"))
        empirical = prices(case)
        n = len(empirical)
        check(bill["key"]==key and bill["n"]==n==len(stored)==1<<case.h, "case size")
        check(bill["digest"]==sha256(",".join(map(str,empirical)).encode()).hexdigest(),
              "integer prices "+key)
        limit = Fraction(doc["real"])*(1<<doc["bits"])*(1+Fraction(doc["spec"]["tolerance"]))
        caps = library.bounds(doc)
        actual = {k:Counter(reads=0,tests=0,direct=0) for k in ACTORS}
        for x,price in zip(stored,empirical,strict=True):
            hit = library.observe(x,caps)
            check(all((library.rows[j][-1]<0)==(price<=limit) for j in hit),"wrong sign")
            for name,w in methods.items():
                s = tuple(w["prefix"])
                if w["test"] is not None:
                    s += tuple(w["low"] if x[w["test"]]<=w["cut"] else w["high"])
                use = timing(s)
                step,tests = min((use[j] for j in hit),default=(12,len(library.full)))
                actual[name].update(reads=step,tests=tests,direct=int(not hit))
        for key2 in ("scalar","batch"):
            actual[key2].update(direct=n)
        check(bill["bills"]==actual and bill["success"]==sum(v<=limit for v in empirical),
              "incorrect verifier work "+key)
        check(len(bill["rounds"])==3,"missing repetition")
        for family in (key.split("-")[0],"total"):
            block = groups.setdefault(family,dict(tasks=0,paths=0,success=0,setup_cpu=0,
                expansion_cpu=0,work={name:Counter() for name in ACTORS},
                cpu={name:[0.,0.,0.] for name in ACTORS},wins=Counter()))
            block["tasks"]+=1
            block["paths"]+=n
            block["success"]+=bill["success"]
            block["setup_cpu"]+=elapsed(bill["setup"])
            block["expansion_cpu"]+=elapsed(bill["expansion"])
            for name in ACTORS:
                block["work"][name].update(actual[name])
                times = []
                for j,r in enumerate(bill["rounds"]):
                    check(set(r)==set(ACTORS),"missing method")
                    block["cpu"][name][j]+=elapsed(r[name])
                    times.append(elapsed(r[name]))
                if median(times)>median(elapsed(r["original"]) for r in bill["rounds"]):
                    block["wins"][name]+=1
        if number%24==0:
            print("checked",number,key,flush=True)
    for b in groups.values():
        b["median_cpu"] = {k:median(v) for k,v in b["cpu"].items()}
    return groups


def run(folder):
    keys = list(fields["keys"](False))+list(signed["s"]["keys"](False))
    check(len(keys)==len(set(keys))==816 and {p.stem for p in folder.glob("*.json")}==set(keys),
          "incomplete timing panel")
    return verify(folder,keys)


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT/"read-cost")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result = run(args.root)
    with args.out.open("xb") as f:
        f.write(raw(result))
    print(result["total"],flush=True)
