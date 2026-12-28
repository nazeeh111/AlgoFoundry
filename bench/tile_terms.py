"""Post-study attribution over all submodels of the deployed seven-term selector.

Reuse the original blind native actor. Only these compact aggregate prices
are published, with a digest of each full deterministic trajectory.
"""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile
import json
from .tile_catalog import token,save
from .tile_panel import compile_group,session
from algofoundry.tiles import require
from tools.tile_lock import registered


def run(driver,out):
    seed=registered()
    with ZipFile("results/tiles/study.zip") as z:
        def doc(name):
            return json.loads(z.read(name+".json"))
        checklist=doc("checked")
        audit=doc("verdict")
        require(token(doc("report"))==audit["summary"] and
                token(checklist)==doc("report")["source"] and audit["seed"]==seed,
                "original panel must be closed")
        rows=[]
        for key,h in doc("certificate")["registry"]:
            data=doc("catalog/"+key)
            require(token(data)==h,"unverified prices")
            rows.append(data)
        terms=json.loads(Path("model/committee.json").read_bytes())
        require(len(terms)==7 and terms==doc("logs/registry")["models"]["learned"],"weights")
    keys=[r["key"] for r in rows]
    fields=list(map(compile_group,rows))
    observations=[]
    for mask in range(1<<len(terms)):
        rule=[x for k,x in enumerate(terms) if mask>>k&1]
        result,_=session(driver,rule,rows,fields,{})
        charges=[len(result[k]["path"]) for k in keys]
        anchor={0:"hash",2:"support",4:"near",15:"remove-products",127:"learned"}.get(mask)
        if anchor:
            require(charges==[checklist["groups"][k][anchor]["price"] for k in keys],
                    "changed historical price")
        observations.append(dict(mask=mask,prices=charges,trace=token(result)))
        if mask%8==7:
            print("replayed",mask+1,flush=True)
    save(out,dict(seed=seed,terms=terms,groups=keys,models=observations,
                  original=token(checklist)))


if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    a.add_argument("--driver",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True)
    run(**vars(a.parse_args()))
