"""Package pinned files only, in stable order, with checksums and readback."""
from __future__ import annotations
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json
import subprocess
import tarfile
import zipfile


def digest(data):
    return sha256(data).hexdigest()


def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with path.open("xb") as out:
            out.write(data)
    if path.read_bytes()!=data:
        raise ValueError(f"different content at {path}, choose a new destination")
    print(path,len(data),digest(data))


def archive(files):
    buf=BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for name,data in sorted(files.items()):
            item=zipfile.ZipInfo(name,(2026,12,19,0,0,0))
            item.create_system=3
            item.external_attr=(0o100755 if name.endswith(".sh") else 0o100644)<<16
            z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
    with zipfile.ZipFile(buf) as z:
        if z.testzip() or sorted(z.namelist())!=sorted(files):
            raise ValueError("invalid archive")
        for name,data in files.items():
            if z.read(name)!=data:
                raise ValueError("ZIP readback mismatch")
    return buf.getvalue()


def paper(get):
    papers=["paper.tex","search.pdf","pair.pdf","coast.pdf","transfer.pdf","limit.pdf"]
    out={k:get("paper/"+k) for k in papers}
    for k in ["verification/basis.py","verification/pair.py","results/basis/cases.json",
              "results/pair/labels.json","results/pair/circuits.json","results/pair/fits.json"]:
        out["anc/"+k]=get(k)
    out["anc/README.txt"]=(
        "From this anc directory run python3 -I verification/basis.py and "
        "python3 -I verification/pair.py. Both require only the standard "
        "library. The main manuscript builds separately with pdflatex.\n").encode()
    out["anc/LICENSE.txt"]=get("LICENSE")
    return archive(out)


def git(*argv):
    return subprocess.check_output(["git",*argv])


def at_revision(commit):
    out={}
    with tarfile.open(fileobj=BytesIO(git("archive","--format=tar",commit))) as arc:
        for item in arc:
            if item.isdir():
                continue
            if not item.isfile() or item.name.split("/")[0] in (".git","work","dist","build"):
                raise ValueError(f"unexpected source item {item.name}")
            out[item.name]=arc.extractfile(item).read()
    return out


def checksums(files):
    return "".join(digest(data)+"  "+name+"\n" for name,data in sorted(files.items())).encode()


def pack(dest,revision):
    commit=git("rev-parse","--verify",revision+"^{commit}").decode().strip()
    base=at_revision(commit)
    paper_zip=paper(base.__getitem__)
    if paper_zip!=base["paper/source.zip"]:
        raise ValueError("committed source bundle differs")
    weights=base["model/model.safetensors"]
    if digest(weights)!="993097fded4add6f3b799c3bb80a205a2facbb3d32d08e6f4b03a6c2482cb45c":
        raise ValueError("unexpected AF3 model")
    hub={k:v for k,v in base.items() if k not in (".gitignore",".gitattributes")}
    hub.update({"PROJECT.md":base["README.md"],"README.md":base["model/README.md"],
                "config.json":base["model/config.json"],"model.safetensors":weights,
                "SOURCE_REVISION.txt":(commit+"\n").encode()})
    hub["SHA256SUMS"]=checksums(hub)
    release={"AlgoFoundry-AF3-Hub.zip":archive(hub),
             "AlgoFoundry-source.zip":archive(base),
             "model.safetensors":weights,
             "echo.af":base["checkpoints/research/101/echo.af"],
             "priority.json":base["model/priority.json"],
             "two-filter-priority.json":base["results/pair/priority.json"],
             "paper.pdf":base["paper/paper.pdf"],
             "paper-source.zip":paper_zip,
             "SOURCE_REVISION.txt":(commit+"\n").encode()}
    release["SHA256SUMS"]=checksums(release)
    for k,v in release.items():
        save(dest/k,v)


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("--paper-only",action="store_true")
    arg.add_argument("--revision",default="HEAD")
    arg.add_argument("--out",type=Path)
    a=arg.parse_args()
    if a.paper_only:
        save(a.out or Path("paper/source.zip"),paper(lambda k:Path(k).read_bytes()))
    else:
        pack(a.out or Path("dist/release"),a.revision)
