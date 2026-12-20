"""Independently replay the two connected, vote-matched teacher examples."""
from itertools import product
from pathlib import Path
import json
import runpy
import sys

queries = runpy.run_path(str(Path(__file__).with_name("queries.py")))
selector = queries["module"]
check = selector["check"]
pair = selector["pair"]


def audit(root):
    def get(name):
        return json.loads((root/"twins"/(name+".json")).read_bytes())
    cases = get("examples")["instances"]
    check(len(cases)==2 and cases[0]["vote_sha256"]==cases[1]["vote_sha256"],"unmatched votes")
    programs = json.loads((root/"selector-test/summary.json").read_bytes())["programs"]
    ids = json.loads((root/"growth/source.json").read_bytes())["initial_ids"]
    votes = queries["committee"](ids)
    predictions = []
    for j,row in enumerate(cases):
        queries["check_matrix"](row,row["rows"],programs,ids,votes)
        g = queries["from_rows"](row["rows"],row["matrix_sha256"])
        paths,rings = selector["links"](g)
        hubs = sorted({u for a,b,k in paths for u in (a,b)})
        check(len(hubs)==8 and len(rings)==5 and all(len(row)==18 for row in rings.values()),"wrong family")
        check(sorted(k for _,_,k in paths)==[5]*5+[6]*2, "wrong lengths")
        # Enumerate all junction selections. A chosen terminal vertex has
        # already been counted in its own terminal cycle.
        values = {}
        interior = set(hubs)-set(rings)
        for picks in product((0,1),repeat=len(hubs)):
            S = frozenset(u for u,i in zip(hubs,picks) if i)
            values[S] = 45+len(S&interior)+sum(
                (k-int(a in S)-int(b in S))//2 for a,b,k in paths)
        best = max(values.values())
        mandatory = set.intersection(*[set(s) for s,x in values.items() if x==best])
        check(len(mandatory)==j and best==row["best"]==62 and len(g)==128, "wrong optimum")
        top = row["proposals"]
        bad = {u for u in top if row["forced"][u]!=best}
        check(len(top)==24 and bad=={u for v in mandatory for u in g[v]} and
              all(row["forced"][u]==61 for u in bad),"unexpected hazards")
        check(len({u for a,b,k in paths if k==6 for u in (a,b) if u in interior})==1+j,
              "location of extended links")
        if j:
            v, = mandatory
            check(sum(v in (a,b) and a in interior and b in interior for a,b,k in paths)==2,
                  "wrong mandatory junction")
        tap_graph = pair["graph"](row["taps"])
        other,attached = selector["links"](tap_graph)
        check(queries["canon"](paths,{u:19 for u in rings})==
              queries["canon"](other,{v:1+len(r) for v,r in attached.items()}),"changed scalar lift")
        pair["expand"](row["program"],row["taps"],best)
        predictions.append([max(selector["run"](g,top,c,rings)) for c in selector["ALL"]])
        print("case",j,len(bad),"unsafe maxima, scalar additions",len(row["program"]["ops"]),flush=True)
    shared = [list(c) for i,c in enumerate(selector["ALL"]) if
              not predictions[0][i] and predictions[1][i]]
    check([sum(1 for x in p if x==j) for j,p in enumerate(predictions)]==[140,624],"counts")
    check(shared==[[0,3,2,0,0,1,0],[1,1,2,1,0,0,0]], "equivalence class")
    check(get("programs")==dict(labels=[0,1],scores=predictions,perfect=shared),"table mismatch")
    for tag,order in [("negative",[0]),("positive",[1]),("joint",[0,1]),("reverse",[1,0]),("flip",[0,1])]:
        fits = get(tag)
        check(len(fits)==5,"replicates")
        correct = 0
        for seed,record in zip([101,211,307,401,503],fits):
            check(all(item["seed"]==seed for item in record["versions"]),"seed")
            selector["replay"](record,[1,0] if tag=="flip" else [0,1],order,predictions)
            correct += record["versions"][-1]["code"] in shared
        print(tag,correct,"of five fits recovered the guaranteed code",flush=True)


if __name__=="__main__":
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results"))
