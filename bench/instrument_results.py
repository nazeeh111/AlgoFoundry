"""Score a closed registered panel. Raw times are reported separately."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from algofoundry.train_correction import read,save
from algofoundry.two_attempts import require
from .instrument_panel import prepare,PRIMARY
from .signed_study import digest,prior
from .signed_metrics import counts,paired


def compare(data):
    groups = {}
    for label in ("total","ray","moment","ray-uniform","moment-uniform","ray-unequal",
                  "moment-unequal","ray-shift","moment-shift"):
        kind,_,profile = label.partition("-")
        tasks = {key:r for key,r in data.items() if label=="total" or
                 (key.startswith(kind+"-") and (not profile or key.endswith("-"+profile)))}
        table = {}
        stats = {}
        for name in next(iter(tasks.values())):
            row = Counter()
            for item in tasks.values():
                row.update(item[name])
            table[name] = row
            if name!=PRIMARY:
                diff = {key:r[name]["loss"]-r[PRIMARY]["loss"] for key,r in tasks.items()}
                stats[name] = paired(diff)
        groups[label] = dict(n=len(tasks),agents=table,comparisons=stats)
    return groups


def wins(groups,controls,shift=False):
    return all(groups[fam+("-shift" if shift else "")]["comparisons"][c]["passes"]
               for fam in ("ray","moment") for c in controls)


def rules(groups,language):
    baseline = ["centroid","fixed","beam-09","beam-14"]
    prior = ["after-216","after-432","after-624"]
    alternatives = ["neighbors","permuted","opposite","dual","incident","swap",
                    "witness","low-only","high-only","vertex","half","double","dual-one"]
    rest = set(groups["total"]["comparisons"])-set(prior+alternatives)
    transfer = wins(groups,baseline)
    overall = wins(groups,groups["total"]["comparisons"])
    out = dict(transfer=transfer,cumulative=transfer and wins(groups,prior),
               shift=wins(groups,baseline,True),controls=wins(groups,alternatives),
               search=wins(groups,rest),local=overall)
    if language:
        out["language"] = wins(language,["qwen"])
        out["combined"] = overall and out["language"]
    return out


def score(seed,reference,ref_time,root,timing,audit,language=None,language_time=None):
    names = [r["key"] for r in prepare(seed)]
    certificate = read(audit)
    registry = prior(root/"actors.json",timing/"actors.json")
    require(certificate["seed"]==seed==registry["seed"] and
            certificate["registry"]==digest(registry) and names==registry["order"]
            and certificate["totals"]["tasks"]==len(names),"panel mismatch")
    agents = registry["agents"]
    costs = {k:Counter() for k in [*agents,"real","calibrate","certificate",
                                  "base","model_load","frozen_load","prompts","inference","setup"]}
    costs["model_load"].update(read(timing/"actors.json")["load"])
    def load(path,watch,tag):
        doc = prior(path/tag,watch/tag)
        require(doc is not None,"missing record")
        return doc,read(watch/tag)
    logs = {}
    hashes = []
    for key in names:
        src,meta = load(reference,ref_time,"reference/"+key+".json")
        runs,tm = load(root,timing,"local/"+key+".json")
        for tag,name in (("real","setup"),("calibrate","solve"),("certificate","verify")):
            costs[tag].update(meta[name])
        hashes.append([digest(src),digest(runs)])
        costs["base"].update(tm["base"])
        logs[key] = {t:counts(runs["runs"][t]) for t in agents}
        for tag,usage in tm["agents"].items():
            costs[tag].update(usage)
    require(digest(hashes)==certificate["records"],"records changed since audit")
    groups = compare(logs)
    frozen = None
    if language:
        require(language_time and certificate["frozen"],"missing frozen audit")
        section = {}
        hashes = []
        for name in sorted(language_time.glob("load-*.json")):
            costs["frozen_load"].update(read(name)["prepare"])
        for file in sorted((language/"language").glob("*.json")):
            block,tm = load(language,language_time,"language/"+file.name)
            hashes.append(digest(block))
            costs["inference"].update(tm["inference"])
            costs["setup"].update(tm["setup"])
            costs["prompts"].update({t:tm[t] for t in ("prompts","tokens","padded")})
            for key,q in block.items():
                section[key] = dict(logs[key],qwen=counts(q))
        require(digest(hashes)==certificate["frozen"] and
                len(section)==certificate["totals"]["frozen"],"changed language results")
        frozen = compare(section)
    else:
        require(certificate["frozen"] is None,"frozen experiment missing")
    result = dict(audit=digest(certificate),groups=groups,subset=frozen,criteria=rules(groups,frozen))
    return result,costs


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for key in ("reference","ref-time","root","timing","language","language-time","out","audit","clocks"):
        p.add_argument("--"+key,type=Path,required=not key.startswith("language"))
    p.add_argument("--seed",required=True)
    args = vars(p.parse_args())
    target,cost_file = args.pop("out"),args.pop("clocks")
    result,costs = score(**args)
    save(target,result)
    save(cost_file,costs)
    print(result["criteria"],result["groups"]["total"]["agents"][PRIMARY],flush=True)
