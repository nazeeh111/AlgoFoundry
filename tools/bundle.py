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


def experiments(get):
    """One TeX master, five vector figures, and an offline verification kit."""
    files=["experiments.tex","orders.pdf","layers.pdf","probes.pdf","progress.pdf","policy.pdf"]
    out={k:get("paper/experiments/"+k) for k in files}
    extra=["verification/"+name+".py" for name in (
        "connections","effects","interaction_times","witnesses","law_results","law_weights",
        "law_inputs","sparsity","experiments")]
    extra+=["algofoundry/"+name+".py" for name in (
        "__init__","interaction_inputs","edit_inputs","complete","distinguish","interaction",
        "laws","realize","extend","effects","hosts","radius")]
    extra+=["model/"+name+".json" for name in ("law","query-order","interaction","second-edits")]
    extra+=["examples/"+name+".json" for name in ("measurements","beyond","interactions")]
    extra+=["tests/sparsity.cpp","tests/test_law_certificates.py","tests/test_complete.py",
            "results/interaction-timing/timings.csv","results/interaction-timing/times.json",
            "results/edit-bench/mesh-edits.json"]
    for group,keys in {
        "":["hosts","radius","hosts-cost","radius-cost","law-cost","law-inputs","law-intervention",
            "law-overlap","sparsity","sparsity-cost","sparse-prefix","sparse-prefix-cost","interaction-report"],
        "laws/":["summary","profiles","selected","order","order-selected","policies",
                 "raw","shuffled","repeat","smaller","connected"],
        "interaction/":["distance","matching","mixture","pairs","reliability","selected","summary"],
        "interaction-small/":["small","lake"],"interaction-shift/":["shift"],
        "law-output/":["inputs","summary"],"law-trial/":["inputs"],
    }.items():
        extra+=["results/"+group+key+".json" for key in keys]
    extra+=["results/"+name+".json.gz" for name in (
        "interaction-small/lake","interaction-small/small","interaction-shift/shift",
        "laws/raw","laws/connected","laws/smaller","laws/repeat","laws/shuffled",
        "law-output/policy")]
    extra+=["results/laws/steps-"+str(seed)+".json.gz" for seed in (101,211,307,401,503)]
    extra.append("results/law-costs/policy.json")
    for family in ("split","tangent","rotation","star-only","path-only","reversal","outside","hardest"):
        for j in range(2 if family=="hardest" else 16):
            tag=f"{family}-{j:02}"
            extra.extend(["results/law-output/"+tag+".json.gz","results/law-costs/"+tag+".json"])
    for name in extra:
        out["anc/"+name]=get(name)
    out["anc/LICENSE.txt"]=get("LICENSE")
    out["anc/README.txt"]=get("paper/experiments/checks.txt")
    return archive(out)


SIGNAL_NETS=("guard","period","section","round","round-joint","marginal")
SIGNAL_RULES=("scan","scan-expanded","round-short")
DISCOVERY_RULES=("correction","intervention","frontier","remaining","acquisition","blend",
                 "screen","read-order","centering","trial-order","committee")
DISCOVERY_EVIDENCE=("program-map","proof-game","teaching-order")
PAPERS={
    "vote":("vote.tex","trade.pdf","cut.pdf","mixture.pdf","repair.pdf","adverse.pdf","checkpoint.pdf","curriculum.pdf"),
    "seven":("seven.tex","path.pdf","readings.pdf","root.pdf","trial.pdf","orders.pdf","silence.pdf"),
    "routed":("routed.tex","lesson.pdf","coverage.pdf","updates.pdf","earlier.pdf","limits.pdf"),
    "ratios":("ratios.tex","correction.pdf","sensitivity.pdf","scaling.pdf","learned.pdf"),
    "space":("space.tex","corner.pdf","gaps.pdf","profiles.pdf","savings.pdf"),
    "tiles":("tiles.tex","fork.pdf","parity.pdf","ratios.pdf"),
    "precision":("precision.tex","jumps.pdf","cumulative.pdf","arithmetic.pdf",
                 "shift.pdf","mixture.pdf","guarantees.pdf"),
    "rice":("rice.tex","widths.pdf","labels.pdf","refresh.pdf","trade.pdf"),
    "evidence":("evidence.tex","responses.pdf","rule-learning.pdf","growth.pdf"),
    "transfer":("transfer.tex","repair.tex","signed-data.tex","switch.pdf","separation.pdf"),
}


def manuscript(name,get,*,lean=False):
    prefix="paper/"+name+"/"
    out={f:get(prefix+f) for f in PAPERS[name]}
    if not lean:
        names=get(prefix+"kit.txt").decode("utf8").splitlines()
        if not names or names!=sorted(set(names)):
            raise ValueError("missing or unordered offline inventory")
        for key in names:
            path=Path(key)
            if (not key or not path.parts or path.is_absolute() or ".." in path.parts
                or path.as_posix()!=key or "\\" in key or
                path.parts[0] not in ("src","data","reviews","algofoundry","bench","docs","verification","examples",
                                       "tools","model","results","paper","tests","formal","demo")):
                raise ValueError("unsafe kit entry "+key)
            out["anc/"+key]=get(key)
        out["anc/LICENSE.txt"]=get("LICENSE")
        out["anc/README.txt"]=get(prefix+"checks.txt")
    return archive(out)


def precision(get,*,lean=False):
    return manuscript("precision",get,lean=lean)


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
    third=experiments(base.__getitem__)
    if third!=base["paper/experiments/source.zip"]:
        raise ValueError("experiments archive differs")
    fourth=precision(base.__getitem__)
    lean=precision(base.__getitem__,lean=True)
    if fourth!=base["paper/precision/source.zip"] or lean!=base["paper/precision/arxiv.zip"]:
        raise ValueError("precision source or verification kit differs")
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
             "experiments.pdf":base["paper/experiments/experiments.pdf"],
             "experiments-source.zip":third,
             "precision.pdf":base["paper/precision/precision.pdf"],
             "precision-source.zip":fourth,
             "precision-arxiv.zip":lean,
             "interaction.json":base["model/interaction.json"],
             "law.json":base["model/law.json"],
             "query-order.json":base["model/query-order.json"],
             "transition.pdf":base["paper/transition/transition.pdf"],
             "transition-source.zip":other,
             "edits.json":base["model/edits.json"],
             "contrast.json":base["model/contrast.json"],
             "second.json":base["model/second.json"],
             "second-edits.json":base["model/second-edits.json"],
             "compact-edits.json":base["results/mini/selected.json"],
             "SOURCE_REVISION.txt":(commit+"\n").encode()}
    for study in ("evidence","transfer","rice","tiles","space","ratios","routed","seven","vote"):
        prefix="paper/"+study+"/"
        release[study+".pdf"]=base[prefix+study+".pdf"]
        for small,suffix in ((True,"arxiv.zip"),(False,"source.zip")):
            raw=manuscript(study,base.__getitem__,lean=small)
            if raw!=base[prefix+suffix]:
                raise ValueError(study+" inputs differ from the saved archive")
            release[study+"-"+suffix]=raw
    for name in DISCOVERY_EVIDENCE:
        release[name+".json"]=base["results/"+name+".json"]
    for name in (*SIGNAL_NETS,*SIGNAL_RULES,*DISCOVERY_RULES):
        release[name+".json"]=base["model/"+name+".json"]
    for name in SIGNAL_NETS:
        release[name+".safetensors"]=base["model/"+name+".safetensors"]
    release["SHA256SUMS"]=checksums(release)
    for k,v in release.items():
        save(dest/k,v)


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    scope=arg.add_mutually_exclusive_group()
    scope.add_argument("--paper-only",action="store_true")
    for name in PAPERS:
        for suffix in ("only","tex"):
            scope.add_argument(f"--{name}-{suffix}",dest="study",action="store_const",
                               const=(name,suffix=="tex"))
    scope.add_argument("--experiments-only",action="store_true")
    scope.add_argument("--transition-only",action="store_true")
    arg.add_argument("--revision",default="HEAD")
    arg.add_argument("--out",type=Path)
    a=arg.parse_args()
    if a.study:
        name,lean=a.study
        dest=Path("paper",name)/("arxiv.zip" if lean else "source.zip")
        save(a.out or dest,manuscript(name,lambda k:Path(k).read_bytes(),lean=lean))
    elif a.paper_only:
        save(a.out or Path("paper/source.zip"),paper(lambda k:Path(k).read_bytes()))
    elif a.experiments_only:
        save(a.out or Path("paper/experiments/source.zip"),experiments(lambda k:Path(k).read_bytes()))
    elif a.transition_only:
        save(a.out or Path("paper/transition/source.zip"),transition(lambda k:Path(k).read_bytes()))
    else:
        pack(a.out or Path("dist/release"),a.revision)
