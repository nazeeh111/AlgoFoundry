"""Pin scored data, frozen models, compiler and source files as one unit."""
from pathlib import Path
from .core import ROOT
from .development import development, phase
from .experiment import SEEDS, curriculum, verify_run, digest
from .matrix import Matrix, SOLVER
from .tasks import corpus
from .splits import general_panel,grid_panel,external_panel,GENERAL,GRID_FAMILIES
import hashlib
import json

FROZEN={"local":"363f98ec021ee3e7c76d4a0438d64e6a2972bfdab0892f06e15ee5d55ecc419b",
        "residual":"7835e214824be936fff379f25603b70716691dc239782d06de42252ddeda25ba"}


def fingerprint_tasks(tasks):
    h=hashlib.sha256()
    for t in tasks:
        h.update(t.encode().encode())
    return h.hexdigest()


def split_audit():
    train=curriculum()
    maximum=max(len(t.edges) for batch in train for t in batch)
    if maximum>32:
        raise ValueError("bad training maximum")
    prior=[t for batch in train for t in batch]
    prior+=development()
    for i,count in enumerate((320,720,680)):
        prior+=phase(i,count,112+i)
    prior+=phase(0,160,612)+phase(1,384,401)
    prior+=[Matrix.masks(t) for t in corpus(["drop","walk","taps","tiles"],256,31)]
    dev={t.canonical() for t in prior}
    seen=set()
    hashes={}
    for family in (*GRID_FAMILIES,"shift","coast",*GENERAL):
        if family in GENERAL:
            tasks=list(general_panel(family))
        elif family=="coast":
            tasks=[g.matrix(name,seed) for name,g,seed in external_panel()]
        else:
            tasks=[g.matrix(name,seed) for name,g,seed in grid_panel(family,24 if family=="shift" else 64)]
        for task in tasks:
            if len(task.edges)<=32 or (task.m==1 and task.n==1):
                raise ValueError("invalid holdout")
            identity=task.canonical()
            if identity in seen or identity in dev:
                raise ValueError(f"duplicate in {family} at {task.name}")
            seen.add(identity)
        hashes[family]=dict(count=len(tasks),digest=fingerprint_tasks(tasks))
    return dict(max_taps=maximum,known_development_and_train=len(dev),
                target_count=len(seen),panels=hashes)


def manifest(root=ROOT, binary=SOLVER):
    for seed in SEEDS:
        verify_run(root/"checkpoints/research"/str(seed),seed)
    for key,h in FROZEN.items():
        if digest(root/"checkpoints/frozen"/(key+".af"))!=h:
            raise ValueError(f"frozen reference changed {key}")
    patterns=["src/*.cpp","src/*.hpp","checkpoints/frozen/*.af",
              "checkpoints/research/*/*.af","checkpoints/research/*/*.json",
              "checkpoints/research/*/*.gz","Makefile","data/ne_110m_land.geojson",
              "docs/protocol.md","docs/training-plan.md"]
    patterns+=["algofoundry/"+f+".py" for f in ["matrix","core","development","tasks","sources",
        "learn","train","experiment","graph","integrity","coast","evaluation","grid",
        "replay","splits","specialize","statistics","diagnostics"]]
    files={}
    for pattern in patterns:
        found=sorted(root.glob(pattern))
        if not found:
            raise ValueError("missing release file "+pattern)
        for file in found:
            files[str(file.relative_to(root))]=digest(file)
    return {"sources":files,"binary":digest(binary),"inputs":split_audit()}


def bind(path, data):
    """A changed build or task digest requires a fresh output directory."""
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if json.loads(path.read_text())!=data:
            raise ValueError(f"execution changed relative to {path}. Choose a fresh directory")
    else:
        if any(path.parent.glob("*.jsonl.gz")):
            raise ValueError("unbound prior scores")
        with path.open("x") as f:
            json.dump(data,f,indent=2,sort_keys=True)
            f.write("\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()
