"""Check all target bounds from both archives, without temporary files.

The default checks provenance, optimizer membership, attained endpoints,
counts and equality with the published range audit. --full also recomputes
all interval boundaries and physical prices, ignoring any local proof cache.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import runpy

V = runpy.run_path(str(Path(__file__).with_name("instrument_ties.py")))
check,raw,token = (V[t] for t in ("check","raw","token"))
TARGET = Path("results/instruments")
ORIGIN = Path("results/centering")
GROUPS = ("ray","moment","ray-shift","moment-shift","total")
GUIDES = ("after-216","after-432","after-624","learned","fixed")


def parse(data):
    x = json.loads(data)
    check(raw(x)==data, "expected canonical JSON")
    return x


def source(directory, name):
    return parse((directory/(name+".json")).read_bytes())


def receipt(archive, item, timer):
    data = archive.read(item)
    stamp = parse(archive.read(timer))
    check(set(stamp)=={"checksum","compute"} and sha256(data).hexdigest()==stamp["checksum"],
          "unbound clock")
    V["q"]["reader"]["timer"](stamp["compute"])
    return parse(data),stamp["compute"]


def records(base=TARGET, full=False):
    audit = source(base, "check")
    seed = (base/"seed.txt").read_text().strip()
    keys = list(V["ops"]["keys"](False))
    check(audit["seed"]==seed and len(keys)==audit["totals"]["tasks"]==960, "population")
    models = source(ORIGIN, "optima")
    check(source(ORIGIN,"optima-check")["signature"]==token(models), "unknown optimizer set")
    marks,rows,clocks = [],[],[]
    prices = 0
    opponents = ("learned","fixed","centroid","beam-09","beam-14")
    losses = {a:[] for a in opponents}
    with ZipFile(base/"cases.zip") as panel, ZipFile(base/"windows.zip") as audit_zip:
        expected = {"tie-run/tie-groups.json","tie-times/tie-total.json"}
        for k in keys:
            expected.update(side+"/ties/"+k+".json" for side in ("tie-run","tie-times"))
        check(len(audit_zip.namelist())==len(expected) and set(audit_zip.namelist())==expected
              and sum(z.file_size for z in audit_zip.infolist())<64*1024**2, "window inventory")
        check(len(set(panel.namelist()))==len(panel.namelist()) and
              sum(z.file_size for z in panel.infolist())<128*1024**2, "primary inventory")
        inputs = parse(panel.read("source/inputs.json"))
        check(inputs["seed"]==seed and [t["key"] for t in inputs["tasks"]]==keys, "statements")
        for k,task in zip(keys,inputs["tasks"],strict=True):
            name = k+".json"
            record,tm = receipt(audit_zip,"tie-run/ties/"+name,"tie-times/ties/"+name)
            check(record["key"]==k and token(task)==record["source"], "case binding")
            local = parse(panel.read("panel/local/"+name))
            reference = parse(panel.read("source/reference/"+name))
            marks.append([token(reference), token(local)])
            ref = reference["proof"]
            check(task==dict(key=k,bits=ref["bits"],spec=ref["spec"]), "different proof")
            if full:
                check(ref["spec"]==V["ops"]["regenerate"](seed,k), "operator mismatch")
                prices += V["inspect"](ref,k,record,models["windows"])
            else:
                prices += len(record["prices"])
            for name in opponents:
                trials = local["runs"][name]["trials"]
                check(all(type(t["success"]) is bool for t in trials) and
                      len(trials)==2-int(trials[0]["success"]), "termination rule")
                losses[name].append(sum(not t["success"] for t in trials))
            clocks.append(tm)
            rows.append(record)
            if full and len(rows)%80==0:
                print("recomputed",len(rows),flush=True)
        report,total = receipt(audit_zip,"tie-run/tie-groups.json","tie-times/tie-total.json")
    check(token(marks)==audit["records"], "primary audit")
    check(report["seed"]==seed and report["registry"]==token(audit) and
          report["cases"]==token(rows) and report["models"]==token(models), "unbound report")
    result = source(base,"tie-check")
    check(result["root"]==token(report) and result["verified"]==len(keys)
          and result["trials"]==prices, "verification totals")
    costs = {"cases":{k:sum(c[k] for c in clocks) for k in ("cpu","wall")},"ranges":total}
    return rows,models,losses,report,result,costs


def verify(base=TARGET,full=False):
    rows,models,_,report,result,costs = records(base, full)
    guides = V["q"]["registry"]()
    scores = source(base,"scores")
    check(scores["audit"]==report["registry"] and set(report["groups"])==set(GROUPS), "audit")
    ranges = {}
    for key in GROUPS:
        family,_,tag = key.partition("-")
        cases = [r for r in rows if key=="total" or (r["key"].startswith(family+"-")
                 and (not tag or r["key"].endswith("-shift")))]
        d = report["groups"][key]
        check(d["n"]==len(cases), "group size")
        ends = [V["examine"](cases,m,h) for m,h in zip(models["models"],d["bounds"],strict=True)]
        fixed = V["examine"](cases,models["models"][-1],d["fixed"],True)
        a,b = ends[-1]
        check(d["all_beat_every_fixed"] is (b<fixed[0]) and
              d["some_beat_every_fixed"] is (a<fixed[0]) and
              d["uniform_over_stages"] is (b<min(x for x,y in ends[:-1])), "separation")
        for i,name in enumerate(GUIDES):
            val = V["achieved"](guides[name], cases, models["models"][min(i,3)], i==4)
            check(val==scores["groups"][key]["agents"][name]["loss"], "primary charge")
        ranges[key] = ends+[fixed]
    check(raw(result["groups"])==raw(ranges), "range mismatch")
    print(json.dumps(result, sort_keys=True))
    print(json.dumps(costs, sort_keys=True))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=TARGET)
    p.add_argument("--full",action="store_true")
    verify(**vars(p.parse_args()))
