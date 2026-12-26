"""Compile exact transfer bills for every subset of optional inequalities.

For a fixed order and path each saved read contributes the OR of its
available proofs. Identical OR terms can be summed. This is a lossless
representation of the bills, including at intermediate libraries for
which no field benchmark was run separately.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from algofoundry.positive import menu
from algofoundry.proof_map import contrasts,resolve
from algofoundry.readout import supports,require
from algofoundry.scan_search import read
from bench.proof_change import cuts
from bench.proof_map import fired


def collapse(prior):
    def prune(node):
        if "test" in node:
            return [node["test"],prune(node["absent"]),prune(node["present"])]
        p=prior["solves"][node["fit"]]["fit"]["adaptive"]
        return [node["loss"],p["cut"]]
    return prune(prior["root"])


def measure(name,actors,masks,mandatory):
    constants=Counter()
    counts={k:Counter() for k in actors}
    all_ids=set(range(len(masks)))
    rows=0
    for filename in sorted(Path("results/read-transfer").glob(name+"-*.json")):
        v=read(filename)
        d=read(Path("results/fields/cases")/filename.name)
        limits=cuts(dict(d["reference"],spec=d["spec"]))
        x=v["stored"]
        rows+=len(x)
        weight=256//len(x)
        witness=[frozenset(fired(r,limits)) for r in x]
        for k,w in actors.items():
            best,terms=contrasts(w,x,masks,witness,mandatory,all_ids)
            constants[k]+=(best+sum(terms.values()))*weight
            counts[k].update({a:n*weight for a,n in terms.items()})
    require(rows==18144,"physical schedule")
    main=read(Path("results/proof-change")/(name+".json"))["scaled"]
    result={}
    extras=all_ids-mandatory
    single={k for k in extras if masks[k].bit_count()==1}
    checks=dict(original=set(),single=single,pairs=extras-single,both=extras)
    tags=dict(a="stage-5/original",b="stage-5/both",c="balanced/original")
    for k,w in actors.items():
        terms=counts[k]
        for group,enabled in checks.items():
            value=constants[k]-sum(charge for ids,charge in terms.items() if set(ids)&enabled)
            require(value==main[group][tags[k]],"transfer summary "+name+"/"+group+"/"+k)
        result[k]=[constants[k],[[list(ids),n] for ids,n in sorted(terms.items())]]
    return result


def generate():
    report=read("results/program-map.json")
    table=report["samples"]["history"]
    other=report["samples"]["balanced"]
    all_ids=set(range(len(report["rules"])))
    mandatory=set(table["base"])
    extras=sorted(all_ids-mandatory)
    require(report["rules"]==[list(r) for r in menu()],"library")
    programs=dict(a=resolve(table,[])[1],b=resolve(table,extras)[1],c=resolve(other,[])[1])
    models={n:dict(order=p.export()) for n,p in programs.items()}
    for label,t in report["samples"].items():
        require(all(s["fit"]["adaptive"] in [w.export() for w in programs.values()]
                    for s in t["solves"]),"unrepresented order")
    masks=list(map(supports,menu()))
    fields={}
    for k in ("heat","aperture"):
        fields[k]=measure(k,programs,masks,mandatory)
        print(k,[len(s) for t,s in fields[k].values()],flush=True)
    rules={str(j):[[i,z] for i,z in enumerate(report["rules"][j]) if z] for j in extras}
    game=read("results/proof-game.json")
    evidence=read("results/positive-check.json")["field"]
    certificates={k:[r["old_worst"],r["bound"]["scaled"]] for k,r in evidence.items()}
    return dict(tables=dict(history=collapse(table),balanced=collapse(other)),models=models,
                game=dict(payoff=game["payoff"],prob=game["p_second"],value=game["worst"],
                          reductions=game["reductions"]),fields=fields,rules=rules,certificates=certificates,
                fits=[len(r["solves"]) for r in (table,other)],
                map_sha256=sha256(Path("results/program-map.json").read_bytes()).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    document=generate()
    with args.out.open("x") as f:
        f.write("globalThis.reversalEvidence="+json.dumps(document,sort_keys=True,separators=(",",":"))+";\n")
