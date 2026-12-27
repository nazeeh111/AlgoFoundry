"""Make a small standalone inference folder with a positive file list.

The directory contains executable modules, earlier models, the disclosed
memory baselines and stripped test statements. Test references and results
are outside this directory. This enforces a data interface in the code,
not OS isolation from a malicious program.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json


def inputs(folder):
    def files():
        for name in ("algofoundry","bench","verification"):
            yield from folder.joinpath(name).glob("*.py")
        for filename in ("centering.json","frontier.json","marginal.json","marginal.safetensors",
                         "correction.json","intervention.json"):
            yield folder/"model"/filename
        for name in ("centering/traces","centering/witness","marginal-controls",
                     "marginal-fit/evolve-101","field-memory"):
            yield folder/"results"/(name+".json")
        for setting in ("conditional","fixed","dual","incident","opposite","permuted"):
            yield folder/"results/centering/models"/(setting+".json")
        for name in ("calibrate","retune","combined"):
            yield folder/"results/influence/full"/(name+".json")
        for mode in ("continuous","binary","blind","fixed","mixed","reverse","interleaved",
                     "reversed-order","cycles","surfaces","derivatives"):
            levels = range(1,6) if mode=="continuous" else (
                [1] if mode in ("cycles","surfaces","derivatives") else [5])
            for j in levels:
                yield folder/"results/correction/fits"/mode/f"checkpoint-{j}.json"
    return sorted(files())


def export(src,dest):
    def write(path,data):
        if path.exists():
            if path.read_bytes()!=data or path.is_symlink():
                raise ValueError("different member "+str(path))
            return
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open("xb") as fp:
            fp.write(data)
    if dest.exists() and any(f.is_symlink() for f in dest.rglob("*")):
        raise ValueError("symlink in inference folder")
    base=Path.cwd()
    if not (base/"bench/instrument_panel.py").is_file():
        raise ValueError("run at repository root")
    specimen=json.loads(src.read_bytes())
    if (set(specimen)!={"seed","tasks"} or not specimen["tasks"] or
        not all(set(e)=={"bits","spec","key"} for e in specimen["tasks"])):
        raise ValueError("unexpected disclosure")
    targets={p.relative_to(base):p for p in inputs(base)}
    targets[Path("inputs.json")]=src
    book={}
    for relative,source in targets.items():
        if not source.is_file() or source.is_symlink():
            raise ValueError("unsafe input "+str(relative))
        data=source.read_bytes()
        book[relative.as_posix()]=sha256(data).hexdigest()
        write(dest/relative,data)
    manifest=(json.dumps(book,sort_keys=True,separators=(",",":"))+"\n").encode()
    write(dest/"FILES.json",manifest)
    if ({p.relative_to(dest) for p in dest.rglob("*") if p.is_file()}
            !=set(targets)|{Path("FILES.json")}):
        raise ValueError("unexpected additional file")
    print(len(book),"inference inputs",sha256(manifest).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    export(a.inputs,a.out)
