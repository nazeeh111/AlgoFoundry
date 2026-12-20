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
    papers=["paper.tex","search.pdf","pair.pdf","coast.pdf","transfer.pdf","limit.pdf",
            "horizon.pdf","queries.pdf","acquisition.pdf"]
    out={k:get("paper/"+k) for k in papers}
    for k in ["verification/basis.py","verification/pair.py","results/basis/cases.json",
              "results/pair/labels.json","results/pair/circuits.json","results/pair/fits.json"]:
        out["anc/"+k]=get(k)
    additions=[
        "verification/horizon.py","verification/four.py","verification/queries.py",
        "verification/selector.py","verification/twins.py","verification/aggregate.py",
        "verification/sharing.py","results/sharing.json",
        "model/fold.json","model/parity-control.json","results/selector-matrices.json.gz",
        "results/grow_test/horizon.json","results/grow_test/four.json","results/control-growth.json",
        "results/growth/source.json","results/growth/active.json","model/selector.json",
        "model/boundary.json"]
    for group,items in {
        "selector":["inputs","learn","pilot","repeat","selected","shuffle","freeze"],
        "selector-test":["summary","trees","structured-chain","structured-fork",
                         "structured-double","random-chain","random-fork","random-double"],
        "aggregate":["3-joint","3-reverse","5-flip","5-joint","5-negative","5-positive",
                     "5-reverse","pair-3","pair-5","reuse","search","selected"],
        "twins":["examples","programs","negative","positive","joint","reverse","flip"],
    }.items():
        additions.extend("results/"+group+"/"+k+".json" for k in items)
    for name in additions:
        out["anc/"+name]=get(name)
    out["anc/README.txt"]=(
        "From the anc directory run the following with Python 3.12.\n"
        "Only the standard library is used. The manuscript builds separately.\n\n"
        "python3 -I verification/basis.py\n"
        "python3 -I verification/pair.py\n"
        "python3 -I verification/horizon.py\n"
        "python3 -I verification/four.py results/growth results/grow_test results/control-growth.json\n"
        "python3 -I verification/queries.py\n"
        "python3 -I verification/twins.py\n"
        "python3 -I verification/aggregate.py\n"
        "python3 -I verification/sharing.py\n").encode()
    out["anc/LICENSE.txt"]=get("LICENSE")
    return archive(out)


def transition(get):
    items=["transition.tex","witness.pdf","dispersion.pdf","lake.pdf","cost.pdf"]
    out={key:get("paper/transition/"+key) for key in items}
    extra=["verification/"+stem+".py" for stem in (
        "pair","selector","queries","aggregate","edits","contrast","mini","initializations",
        "transition","lean")]
    extra+=["formal/"+name for name in ("Forest.lean","Contrast.lean","Accept.lean","lean-toolchain")]
    extra+=["model/"+name+".json" for name in (
        "edits","second-edits","fold","parity-control","contrast","second")]
    extra+=["results/selector-matrices.json.gz","results/binary-time/binary.csv"]
    for group,names in {
        "":["initializations","binary","edits-cost","edit-eval-cost","contrast-cost","second-cost","mini-cost"],
        "mini/":["inputs","rounds","charges","selected"],
        "edits/":["branch","certificates","chain","decisions","given","incorrect","paths","report","selected"],
        "aggregate/":["pair-3","pair-5","3-joint","5-joint","5-reverse","5-flip"],
        "contrast/":["learn","dispersion","test"],
        "second/":["learn","scores","charges","reuse"],
        "selector-test/":["random-chain","random-double","random-fork","structured-chain",
                          "structured-double","structured-fork","trees","summary"],
        "binary-time/":["times"],"edit-test/":["accuracy"],"edit-bench/":["mesh-edits"],
    }.items():
        extra.extend("results/"+group+name+".json" for name in names)
    for name in extra:
        out["anc/"+name]=get(name)
    out["anc/LICENSE.txt"]=get("LICENSE")
    out["anc/README.txt"]=(
        "Use Python 3.12 from anc. These checks require only its standard library.\n"
        "The first reconstructs the small example from raw filters and sparse matrices.\n"
        "The full repository includes the separate training and native benchmarking code.\n\n"
        "python3 -I verification/mini.py\n"
        "python3 -I verification/transition.py ../transition.tex\n"
        "python3 -I verification/edits.py\n"
        "python3 -I verification/contrast.py\n"
        "python3 -I verification/initializations.py\n\n"
        "For the two-junction proof, install Lean 4.19.0 and run\n"
        "python3 -I verification/lean.py --lean /path/to/lean\n").encode()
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


def hub_files(commit,base):
    weights=base["model/model.safetensors"]
    hub={k:v for k,v in base.items() if k not in (".gitignore",".gitattributes")}
    hub.update({"PROJECT.md":base["README.md"],"README.md":base["model/README.md"],
                "config.json":base["model/config.json"],"model.safetensors":weights,
                "SOURCE_REVISION.txt":(commit+"\n").encode()})
    hub["SHA256SUMS"]=checksums(hub)
    return hub


def pack(dest,revision):
    commit=git("rev-parse","--verify",revision+"^{commit}").decode().strip()
    base=at_revision(commit)
    paper_zip=paper(base.__getitem__)
    if paper_zip!=base["paper/source.zip"]:
        raise ValueError("committed source bundle differs")
    other=transition(base.__getitem__)
    if other!=base["paper/transition/source.zip"]:
        raise ValueError("transition archive differs")
    weights=base["model/model.safetensors"]
    if digest(weights)!="993097fded4add6f3b799c3bb80a205a2facbb3d32d08e6f4b03a6c2482cb45c":
        raise ValueError("unexpected AF3 model")
    hub=hub_files(commit,base)
    release={"AlgoFoundry-AF3-Hub.zip":archive(hub),
             "AlgoFoundry-source.zip":archive(base),
             "model.safetensors":weights,
             "echo.af":base["checkpoints/research/101/echo.af"],
             "priority.json":base["model/priority.json"],
             "fold.json":base["model/fold.json"],
             "parity-control.json":base["model/parity-control.json"],
             "selector.json":base["model/selector.json"],
             "boundary.json":base["model/boundary.json"],
             "two-filter-priority.json":base["results/pair/priority.json"],
             "paper.pdf":base["paper/paper.pdf"],
             "paper-source.zip":paper_zip,
             "transition.pdf":base["paper/transition/transition.pdf"],
             "transition-source.zip":other,
             "edits.json":base["model/edits.json"],
             "contrast.json":base["model/contrast.json"],
             "second.json":base["model/second.json"],
             "second-edits.json":base["model/second-edits.json"],
             "compact-edits.json":base["results/mini/selected.json"],
             "SOURCE_REVISION.txt":(commit+"\n").encode()}
    release["SHA256SUMS"]=checksums(release)
    for k,v in release.items():
        save(dest/k,v)


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    scope=arg.add_mutually_exclusive_group()
    scope.add_argument("--paper-only",action="store_true")
    scope.add_argument("--transition-only",action="store_true")
    arg.add_argument("--revision",default="HEAD")
    arg.add_argument("--out",type=Path)
    a=arg.parse_args()
    if a.paper_only:
        save(a.out or Path("paper/source.zip"),paper(lambda k:Path(k).read_bytes()))
    elif a.transition_only:
        save(a.out or Path("paper/transition/source.zip"),transition(lambda k:Path(k).read_bytes()))
    else:
        pack(a.out or Path("dist/release"),a.revision)
