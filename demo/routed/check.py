"""Compare the actual standalone HTML's scripts and simulations against Python."""
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from algofoundry.routed import additive,signatures,build
from algofoundry.weighted_edge import book
from bench.routed_train import pool,discover
from verification.routed import archive,universe,check,pack
from verification.weighted_edge import reconstruct,simulate


class Local(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.references=set()
        self.scripts=0
        self.protected=False

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        check("src" not in a and tag not in ("iframe","object","link","form"),"external resource")
        if "id" in a:
            check(a["id"] not in self.ids,"duplicate element")
            self.ids.add(a["id"])
        if tag=="script":
            self.scripts+=1
        for k in ("for","aria-labelledby"):
            if k in a:
                self.references.add(a[k])
        if "href" in a:
            if a["href"].startswith("#"):
                self.references.add(a["href"][1:])
            else:
                check(a["href"].startswith("https://github.com/nazeeh111/AlgoFoundry"),"external link")
        if a.get("http-equiv")=="Content-Security-Policy":
            self.protected="default-src 'none'" in a["content"]


def compare_fits(records,fits):
    models=records["policies"]
    check(set(fits)=={"two","three","final","restored","no_replay","pooled","dense"},"fit coverage")
    for name,fit in fits.items():
        if name=="restored":
            tasks=records["blocks"][2]+[t for t in records["blocks"][1] if t["values"]==[3,1,1]]
            start=models["three"]["weights"]
            policy,history=discover(pool(tasks),start)
        else:
            policy=models[name]
            seq=records["search"][name]
            start=seq["initial"]
            history=seq["rounds"]
            tasks=sum((records["blocks"][j] for j in seq["groups"]),[])
        mask=policy["mask"]
        expected=dict(mask=mask,w=policy["weights"],tried=len(history),updates=history[-1][2],
                      tasks=sum("edges" in t for t in tasks),comparisons=len(pool(tasks)),
                      entering=[v if mask>>i&1 else 0 for i,v in enumerate(start)])
        check(pack(expected)==pack(fit),"changed fit "+name)
    check(fits["restored"]["w"]==fits["final"]["w"],"replay mismatch")
    check(pack(models["final"])==Path("model/routed.json").read_bytes(),"deployment mismatch")


def compare_trials(traces,fits):
    check(len(traces)==21,"traces")
    for t,(example,model) in zip(traces,((i,f) for i in range(3) for f in fits.values()),strict=True):
        p,n=(0,29,43)[example],(0,58,86)[example]
        if n:
            medium=(2,4,7) if p==29 else (2,2,9)
            factors=(24,1,1) if p==29 else (1,-4,-14)
            taps=((56,6),(58,24)) if p==29 else ((84,-9),(86,1))
            pulse=t["simulation"]
            ys=[tuple(map(int,v)) for v in pulse["signals"]]
            check(len(ys)==n+1 and all(sum(v!=0 for v in row)==1 and
                  max(map(abs,row)) in (1,2) for row in ys),"boundary condition")
            z=reconstruct(ys,medium)
            check(simulate(z,medium)==ys,"direct step check")
            check([(a["site"],a["factor"],tuple(map(int,a["values"]))) for a in pulse["read"]]==
                  [(j,k,z[j]) for j,k in taps],"site read")
            obs=[sum(k*z[j][c] for j,k in taps)%p for c in range(3)]
            check(obs==pulse["actual"] and ys[n][t["truth"]]!=0,"physical answer")
            sets=book(p,factors)
        else:
            sets=additive([{-3,3},{-1,1},{-1,1}])
            obs=[0,1,0]
            check(t["simulation"] is None,"unexpected simulation")
        policy=dict(mask=model["mask"],weights=model["w"],subsets=["empty","A","B","AB","C","AC","BC","ABC"])
        signs=signatures(sets)
        program=build(policy,sets.__getitem__)
        values=[program.table.get(v,0) for v in obs]
        leaders=[i for i in range(3) if values[i]==max(values)]
        check(t["example"]==example and t["observations"]==obs and
              t["signatures"]==[signs[x] for x in obs] and t["scores"]==values and
              t["leaders"]==leaders and t["correct"]==(leaders==[t["truth"]]),"trial result")


def main():
    local=Local()
    local.feed((HERE/"index.html").read_text())
    local.close()
    check(local.references<=local.ids and local.scripts==3 and local.protected,"HTML wiring")
    graphic=ElementTree.parse(HERE/"preview.svg")
    check(graphic.getroot().attrib["viewBox"]=="0 0 1100 478","preview dimensions")
    trial=json.loads(subprocess.check_output(["node",str(HERE/"check.cjs")]))
    compare_fits(archive(),trial["fits"])
    check(sorted(universe())==sorted(tuple(t) for t in trial["pairs"]),"universal domain")
    compare_trials(trial["trace"],trial["fits"])
    check(trial["restored"]["updates"]==trial["fits"]["restored"]["updates"],"export")
    print("Matched seven fits including every update, 752 possible pairs and 21 default trials")
    print("Checked all controls, 27 routings per case, exact physical vectors and saved replay")


if __name__=="__main__":
    main()
