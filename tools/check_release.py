"""Check GitHub asset bytes and the Hub mirror before running any archive code."""
from __future__ import annotations
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import json
import re
import runpy
import zipfile

CHECKPOINT = "993097fded4add6f3b799c3bb80a205a2facbb3d32d08e6f4b03a6c2482cb45c"
NATIVE = "5576172b17d01bf88946c0534937ab521f53a96f4d51e140877416cc51de2958"
DIRECT = {
    "model.safetensors":"model/model.safetensors",
    "echo.af":"checkpoints/research/101/echo.af",
    "priority.json":"model/priority.json",
    "boundary.json":"model/boundary.json",
    "two-filter-priority.json":"results/pair/priority.json",
    "selector.json":"model/selector.json",
    "fold.json":"model/fold.json",
    "parity-control.json":"model/parity-control.json",
    "paper.pdf":"paper/paper.pdf",
    "paper-source.zip":"paper/source.zip",
    "experiments.pdf":"paper/experiments/experiments.pdf",
    "experiments-source.zip":"paper/experiments/source.zip",
    "precision.pdf":"paper/precision/precision.pdf",
    "precision-source.zip":"paper/precision/source.zip",
    "precision-arxiv.zip":"paper/precision/arxiv.zip",
    "interaction.json":"model/interaction.json",
    "law.json":"model/law.json",
    "query-order.json":"model/query-order.json",
    "transition.pdf":"paper/transition/transition.pdf",
    "transition-source.zip":"paper/transition/source.zip",
    "edits.json":"model/edits.json",
    "contrast.json":"model/contrast.json",
    "second.json":"model/second.json",
    "second-edits.json":"model/second-edits.json",
    "compact-edits.json":"results/mini/selected.json",
}


# Run the trusted local decoder, never a module from the downloaded ZIP.
signals=runpy.run_path(str(Path(__file__).with_name("signal_weights.py")))
for model in (*signals["RUNS"],*signals["SMALL"]):
    DIRECT[model+".json"]="model/"+model+".json"
for model in signals["RUNS"]:
    DIRECT[model+".safetensors"]="model/"+model+".safetensors"


discovery=runpy.run_path(str(Path(__file__).with_name("discovery_weights.py")))
for model in discovery["ROWS"]:
    DIRECT[model+".json"]="model/"+model+".json"
for name in ("program-map","proof-game","teaching-order"):
    DIRECT[name+".json"]="results/"+name+".json"
for study in ("evidence","transfer","rice","tiles","space","ratios","routed","seven","vote"):
    DIRECT[study+".pdf"]="paper/"+study+"/"+study+".pdf"
    for kind in ("source.zip","arxiv.zip"):
        DIRECT[study+"-"+kind]="paper/"+study+"/"+kind


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def inventory(files):
    items = {k:v for k,v in files.items() if k!="SHA256SUMS"}
    expected = "".join(digest(data)+"  "+name+"\n" for name,data in sorted(items.items()))
    check(files["SHA256SUMS"] == expected.encode(), "manifest or content mismatch")


def members(raw):
    with zipfile.ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        check(len(names)==len(set(names)) and sum(a.file_size for a in z.infolist())<256*1024**2,
              "unexpected archive size or duplicate entry")
        for name in names:
            p = PurePosixPath(name)
            check(not p.is_absolute() and ".." not in p.parts and p.as_posix()==name
                  and "\\" not in name and not name.endswith("/"), "invalid member")
        return {name:z.read(name) for name in names}


def verify(root, commit):
    names = set(DIRECT) | {"AlgoFoundry-AF3-Hub.zip","AlgoFoundry-source.zip",
                           "SHA256SUMS","SOURCE_REVISION.txt"}
    files = {k:(root/k).read_bytes() for k in names}
    inventory(files)
    check(re.fullmatch("[0-9a-f]{40}",commit) and files["SOURCE_REVISION.txt"]==(commit+"\n").encode(),
          "wrong release revision")
    check(digest(files["model.safetensors"])==CHECKPOINT and digest(files["echo.af"])==NATIVE,
          "unexpected AF3 weights")
    source = members(files["AlgoFoundry-source.zip"])
    hub = members(files["AlgoFoundry-AF3-Hub.zip"])
    inventory(hub)
    check(hub["model.safetensors"]==files["model.safetensors"] and
          hub["README.md"]==source["model/README.md"] and
          hub["SOURCE_REVISION.txt"]==files["SOURCE_REVISION.txt"] and
          hub["config.json"]==source["model/config.json"], "Hub root mismatch")
    extras = {"PROJECT.md","config.json","model.safetensors","SOURCE_REVISION.txt","SHA256SUMS"}
    keys = set(source)-{".gitignore",".gitattributes"}
    check(set(hub)==keys|extras,"unexpected Hub layout")
    for k in keys:
        check(hub["PROJECT.md" if k=="README.md" else k]==source[k],"Hub mirror differs at "+k)
    for name,k in DIRECT.items():
        check(source[k]==files[name],"direct download differs at "+name)
    def manuscript(archive,folder,main):
        entries = members(files[archive])
        check({main,"anc/README.txt","anc/LICENSE.txt"}<=entries.keys(), "incomplete manuscript")
        for name,data in entries.items():
            if name=="anc/README.txt":
                continue
            key = name[4:] if name.startswith("anc/") else folder+name
            check(source["LICENSE" if name=="anc/LICENSE.txt" else key]==data, "paper mismatch at "+name)
        return entries
    paper = manuscript("paper-source.zip","paper/","paper.tex")
    study = manuscript("transition-source.zip","paper/transition/","transition.tex")
    trial = manuscript("experiments-source.zip","paper/experiments/","experiments.tex")
    check(trial["anc/README.txt"]==source["paper/experiments/checks.txt"],"audit instructions differ")
    precision=manuscript("precision-source.zip","paper/precision/","precision.tex")
    check(precision["anc/README.txt"]==source["paper/precision/checks.txt"],"precision instructions differ")
    lean=members(files["precision-arxiv.zip"])
    check(lean=={p:b for p,b in precision.items() if not p.startswith("anc/")} and
          set(lean)=={"precision.tex","jumps.pdf","cumulative.pdf","arithmetic.pdf",
                     "shift.pdf","mixture.pdf","guarantees.pdf"},"precision manuscript contents")
    anc={k[4:] for k in precision if k.startswith("anc/")}
    kit=set(source["paper/precision/kit.txt"].decode().splitlines())
    check(anc==kit|{"LICENSE.txt","README.txt"},"incomplete verification kit")
    papers={}
    for name,required in (
            ("vote",{"vote.tex","trade.pdf","cut.pdf","mixture.pdf","repair.pdf","adverse.pdf","checkpoint.pdf","curriculum.pdf"}),
            ("seven",{"seven.tex","path.pdf","readings.pdf","root.pdf","trial.pdf","orders.pdf","silence.pdf"}),
            ("routed",{"routed.tex","lesson.pdf","coverage.pdf","updates.pdf","earlier.pdf","limits.pdf"}),
            ("ratios",{"ratios.tex","correction.pdf","sensitivity.pdf","scaling.pdf","learned.pdf"}),
            ("space",{"space.tex","corner.pdf","gaps.pdf","profiles.pdf","savings.pdf"}),
            ("tiles",{"tiles.tex","fork.pdf","parity.pdf","ratios.pdf"}),
            ("rice",{"rice.tex","widths.pdf","labels.pdf","refresh.pdf","trade.pdf"}),
            ("evidence",{"evidence.tex","growth.pdf","responses.pdf","rule-learning.pdf"}),
            ("transfer",{"transfer.tex","signed-data.tex","repair.tex","switch.pdf","separation.pdf"})):
        prefix="paper/"+name+"/"
        archive=manuscript(name+"-source.zip",prefix,name+".tex")
        mini=members(files[name+"-arxiv.zip"])
        extra=set(source[prefix+"kit.txt"].decode().splitlines())|{"LICENSE.txt","README.txt"}
        check(archive["anc/README.txt"]==source[prefix+"checks.txt"],"wrong verification notes "+name)
        check(set(archive)==required|{"anc/"+p for p in extra},"wrong member inventory "+name)
        check(set(mini)==required and all(mini[k]==archive[k] for k in required),
              "different typesetting bundle "+name)
        papers[name]=dict(offline_members=len(archive),arxiv_members=len(mini),
                          pdf_sha256=digest(files[name+".pdf"]))
    devices=discovery["verify"](source.__getitem__)
    weights=signals["verify"](source.__getitem__)
    check(weights==signals["verify"](lambda k:precision["anc/"+k]),"kit weights differ")
    config=json.loads(hub["config.json"])
    check(set(config["signal_models"])==set(weights),"model inventory")
    check(config["discovery_models"]==devices,"discovery export or source declaration")
    for name,metadata in devices.items():
        check(hub[metadata["weights"]]==files[name+".json"] and
              digest(files[name+".json"])==metadata["sha256"],"model integrity "+name)
    for model,proof in weights.items():
        meta=config["signal_models"][model]
        entry=meta["weights"]
        check(entry=="model/"+model+(".safetensors" if model in signals["RUNS"] else ".json")
              and meta["interface"]=="model/"+model+".json","wrong file mapping "+model)
        check(hub[entry]==files[entry.split("/")[-1]] and
              digest(hub[entry])==proof["sha256"]==meta["sha256"],
              "advertised weights differ "+model)
        check("parameters" not in proof or proof["parameters"]==meta["parameters"],"model shape "+model)
    for name,record in (("law","laws/selected"),("query-order","laws/order-selected"),
                        ("interaction","interaction/selected")):
        check(files[name+".json"]==source["results/"+record+".json"],"fit mismatch "+name)
    def result(name):
        return json.loads(source["results/"+name+".json"])
    learned = {"contrast":result("contrast/learn")[0],"second":result("second/learn")["101"]["hidden"],
               "edits":result("edits/chain")["released"][0],
               "second-edits":result("second/charges")["101"]["hidden"]["run"],
               "compact-edits":result("mini/charges")["101"]["charge"]}
    for key,run in learned.items():
        fit = json.loads(files[key+".json"])
        check(fit==run["versions"][-1], "training history mismatch "+key)
        check(fit["code"]==[r.index(max(r)) for r in fit["logits"]], "decoding mismatch "+key)
    for name in ("fold","second"):
        target = "edits" if name=="fold" else "second-edits"
        check(json.loads(files[name+".json"])["logits"][1:3]==json.loads(files[target+".json"])["logits"][:2],
              "saved transition changed")
    for model,run in [("fold","aggregate"),("selector","selector"),("boundary","growth")]:
        check(files[model+".json"]==source["results/"+run+"/selected.json"],"fit mismatch")
    control = json.loads(source["results/aggregate/3-joint.json"])[0]["versions"][-1]
    check(json.loads(files["parity-control.json"])==control, "control mismatch")
    return dict(commit=commit, assets=len(names),hub_members=len(hub),source_members=len(source),
                discovery_models=devices,papers=papers,
                precision_members=len(precision),arxiv_members=len(lean),signal_models=weights,
                precision_sha256=digest(files["precision.pdf"]),
                paper_members=len(paper),transition_members=len(study),safetensors_sha256=CHECKPOINT,
                experiment_members=len(trial),experiments_sha256=digest(files["experiments.pdf"]),
                pdf_sha256=digest(files["paper.pdf"]),transition_sha256=digest(files["transition.pdf"]))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--commit",required=True,help="expected 40-character release commit")
    a = p.parse_args()
    print(json.dumps(verify(a.folder,a.commit),indent=2))
