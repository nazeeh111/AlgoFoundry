"""Check GitHub asset bytes and the Hub mirror before running any archive code."""
from __future__ import annotations
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import json
import re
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
}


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
        check(len(names)==len(set(names)) and sum(a.file_size for a in z.infolist())<128*1024**2,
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
    paper = members(files["paper-source.zip"])
    for name,data in paper.items():
        if name=="anc/README.txt":
            continue
        key = name[4:] if name.startswith("anc/") else "paper/"+name
        check(source["LICENSE" if name=="anc/LICENSE.txt" else key]==data, "paper mismatch at "+name)
    for model,run in [("fold","aggregate"),("selector","selector"),("boundary","growth")]:
        check(files[model+".json"]==source["results/"+run+"/selected.json"],"fit mismatch")
    control = json.loads(source["results/aggregate/3-joint.json"])[0]["versions"][-1]
    check(json.loads(files["parity-control.json"])==control, "control mismatch")
    return dict(commit=commit, assets=len(names),hub_members=len(hub),source_members=len(source),
                paper_members=len(paper),safetensors_sha256=CHECKPOINT,pdf_sha256=digest(files["paper.pdf"]))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--commit",required=True,help="expected 40-character release commit")
    a = p.parse_args()
    print(json.dumps(verify(a.folder,a.commit),indent=2))
