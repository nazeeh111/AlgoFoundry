"""Recompute every decision and paired sign probability without scoring code."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import runpy

old = runpy.run_path(str(Path(__file__).with_name("signed_results.py")))
read,raw,check = (old[k] for k in ("read","raw","check"))


def verify_views(groups,data,actors):
    expected = {"total","ray","moment"}|{fam+"-"+p for fam in ("ray","moment")
                                        for p in ("uniform","unequal","shift")}
    check(set(groups)==expected,"subset inventory")
    hits = set()
    for label,view in groups.items():
        keys = []
        for key in data:
            family,_,_,_,p = key.split("-")
            if label in ("total",family,family+"-"+p):
                keys.append(key)
        check(view["n"]==len(keys),"task count")
        check(set(view["agents"])==set(actors) and
              set(view["comparisons"])==set(actors)-{"learned"},"missing comparator")
        scores = {}
        for a in actors:
            table = {k:data[k][a] for k in keys}
            first = sum(int(row["trials"][0]["success"]) for row in table.values())
            both = sum(any(t["success"] for t in row["trials"]) for row in table.values())
            failed = {k:sum(not t["success"] for t in row["trials"]) for k,row in table.items()}
            result = dict(first=first,both=both,loss=sum(failed.values()),
                          queries=sum(len(row["trials"]) for row in table.values()),
                          unique=sum(row["distinct"] for row in table.values()),
                          prefixes=sum(row["prefixes"] for row in table.values()))
            check(result==view["agents"][a] and result["queries"]==2*len(keys)-first and
                  result["loss"]==result["queries"]-both,"accounting "+label+"/"+a)
            scores[a] = failed
        for a,U in view["comparisons"].items():
            expected = old["compare"]({k:scores[a][k]-scores["learned"][k] for k in keys})
            check(U==expected,"sign or threshold "+label+"/"+a)
            if U["passes"]:
                hits.add((label,a))
    return hits


def run(root,audit,report,language):
    index = read(root/"actors.json")
    approved = read(audit)
    results = read(report)
    check(sha256(json.dumps(approved,sort_keys=True,separators=(",",":")).encode()).hexdigest()
          ==results["audit"],"changed audit")
    records = {k:read(root/"local"/(k+".json"))["runs"] for k in index["order"]}
    check(len(records)==approved["totals"]["tasks"],"missing tasks")
    actors = set(index["agents"])
    verified = verify_views(results["groups"],records,actors)
    base = {"centroid","fixed","beam-09","beam-14"}
    checkpoints = {"after-216","after-432","after-624"}
    agents = {s for s in actors if s.startswith(("beam-","frontier","puct-","discrepancy-"))}
    agents |= {"centroid","fixed","initial","trained","intervention","retry-only","knn",
               "portfolio","random"}
    controls = actors-agents-checkpoints-{"learned"}
    check(len(controls)==13 and len(actors)==54,"unexpected actor count")
    def pass_all(tests,source=verified,suffix=""):
        return all((k+suffix,name) in source for name in tests for k in ("ray","moment"))
    decisions = dict(transfer=pass_all(base),cumulative=pass_all(base|checkpoints),
                     shift=pass_all(base,suffix="-shift"),search=pass_all(agents),
                     controls=pass_all(controls),local=pass_all(actors-{"learned"}))
    if language is not None:
        subset = {}
        for file in sorted((language/"language").glob("*.json")):
            for k,item in read(file).items():
                check(k not in subset and k.split("-")[-2]=="0","unexpected external case")
                subset[k] = dict(records[k],qwen=item)
        check(len(subset)==approved["totals"]["frozen"],"incomplete language panel")
        panel = verify_views(results["subset"],subset,actors|{"qwen"})
        decisions["language"] = pass_all({"qwen"},panel)
        decisions["combined"] = decisions["local"] and decisions["language"]
    else:
        check(results["subset"] is None and approved["frozen"] is None,"undeclared subset")
    check(decisions==results["criteria"],"registered criteria differ")
    return dict(seed=index["seed"],criteria=decisions,
                exposures=sum(len(r) for r in records.values()),
                first_only={label:table["agents"]["learned"] for label,table in
                            results["groups"].items() if label in ("ray","moment","total")})


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("root","audit","report","language","out"):
        p.add_argument("--"+key,type=Path,required=key!="language")
    a=p.parse_args()
    response=run(a.root,a.audit,a.report,a.language)
    with a.out.open("xb") as fp:
        fp.write(raw(response))
    print(response,flush=True)
