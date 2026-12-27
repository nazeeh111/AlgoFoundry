"""Post hoc decomposition of signed study failures.

This joins two already closed experiments. The independent read audit
checked all proof bits. Reprice unresolved paths and check every actor
submission against the resulting table. For a reachable miss, report
the first layer where all successful continuations were discarded.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import runpy

v = runpy.run_path(str(Path(__file__).with_name("signed_results.py")))
c = v["controller"]
f = c["f"]
check, read, raw = (v[k] for k in ("check","read","raw"))


def locate(task,ranker,winners,trials):
    # The only labels used for this diagnostic are from the independently
    # closed all-path table. Ranking itself gets the unlabelled prefixes.
    agent = f["Independent"](task)
    nodes = [1]
    first = None
    for depth in range(1,task.h+1):
        w = ranker["finish" if depth == task.h else "keep"]
        layer = f["children"](nodes)
        nodes = sorted(layer,key=lambda i:(f["dot"](agent.value(i),w),i))[:2]
        alive = {n >> (task.h-depth) for n in winners}
        if first is None and not alive.intersection(nodes):
            first = dict(layer=depth,remaining=task.h-depth,
                         retained=[format(q,"b")[1:] for q in nodes],
                         lost=[format(q,"b")[1:] for q in layer if q in alive])
    check(nodes == [int("1"+item["path"],2) for item in trials], "different final beam")
    check(first and first["lost"], "path survived despite failed search")
    return first


def report(root):
    panel = root/"signed"
    access = root/"signed-reads"
    close = read(root/"signed-check.json")
    proof = read(root/"signed-reads-check.json")["numbers"]
    manifest = read(panel/"run.json")
    summary = read(panel/"summary.json")["groups"]
    check(len(manifest["keys"]) == close["cases"] == proof["cases"] == 384, "open study")
    primary = read(panel/"models.json")["rankers"]["frontier"]
    groups = {}
    missed = {}
    impossible = []
    fallback = {}
    for j,key in enumerate(manifest["keys"]):
        if j%12 == 0:
            language = read(panel/"language"/f"{j//12:03}.json")
        cert = read(panel/"reference"/(key+".json"))["proof"]
        result = read(access/"cases"/(key+".json"))
        actions = read(panel/"local"/(key+".json"))["runs"]
        actions["qwen"] = language[key]
        check(result["key"]==key and len(actions)==close["labels"],"identity")
        text = result["signs"]["full"]
        check(len(text)==result["paths"]==1 << (len(cert["spec"]["channels"])-1), "width")
        truth = list(text)
        if "?" in text:
            obj = c["case"](cert)
            for k,(price,curve) in enumerate(v["reader"]["observed"](obj)):
                bit = str(int(price <= obj.ref+obj.budget))
                check(text[k] in (bit,"?"),"direct price mismatch")
                if text[k] == "?":
                    fallback[key+"/"+format(k,f"0{obj.h}b")] = dict(price=price,success=bit=="1")
                    truth[k] = bit
        check(set(truth) <= {"0","1"}, "unanswered purchase")
        winners = {k+len(truth) for k,b in enumerate(truth) if b == "1"}
        solutions = set()
        for name,log in actions.items():
            for item in log["trials"]:
                node = int("1"+item["path"],2)
                check(len(truth) <= node < 2*len(truth) and
                      item["success"] == (node in winners), "incompatible path decision")
                if item["success"]:
                    solutions.add(name)
        if not winners:
            impossible.append(key)
        elif "frontier" not in solutions:
            missed[key] = dict(passing=len(winners),other=sorted(solutions),
                **locate(c["case"](cert),primary,winners,actions["frontier"]["trials"]))
        group = key.split("-")[0]
        tally = groups.setdefault(group,Counter())
        primary_calls = actions["frontier"]["trials"]
        tally.update(tasks=1,paths=len(truth),passing=len(winners),
                     reachable=int(bool(winners)),single=int(len(winners)==1),
                     any_actor=int(bool(solutions)),primary=int("frontier" in solutions),
                     recovered=int("frontier" in solutions and len(primary_calls)==2),
                     final_discard=int(key in missed and not missed[key]["remaining"]),
                     keep_discard=int(key in missed and missed[key]["remaining"]>0))
        for tag in ("only-keep","only-finish","frontier-initial","after-6","beam-09"):
            calls = actions[tag]["trials"]
            tally["changed_submission/"+tag] += int(calls != primary_calls)
            tally["changed_failure_count/"+tag] += int(
                sum(not r["success"] for r in calls) != sum(not r["success"] for r in primary_calls))
    check(sum(g["passing"] for g in groups.values())==proof["passes"] and
          sum(g["paths"] for g in groups.values())==proof["paths"], "coverage")
    for family,t in groups.items():
        a = summary[family]["agents"]["frontier"]
        check(t["primary"] == a["both"] and
              t["primary"]+t["final_discard"]+t["keep_discard"] == t["reachable"] and
              a["loss"] == 2*(t["tasks"]-t["reachable"]+t["final_discard"]+t["keep_discard"])+
                          t["recovered"], "unexplained failure")
    return dict(groups=groups,unreachable=impossible,missed=missed,direct=fallback)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    data=report(Path("results"))
    with args.out.open("xb") as handle:
        handle.write(raw(data))
    print(data["groups"])
