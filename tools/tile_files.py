"""Build and verify a compact archive of a tile experiment without extracting it."""
from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import Path as ZPath, ZipFile, ZipInfo, ZIP_DEFLATED
import json
import re
import runpy

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/"results/tiles"
DEV=FOLDER/"development.zip"
DEVSEED="development-1417729"
SHORT=("certificate","checked","report","verdict","overlap")
FIXED=("hash","direct","predicted","support","near","uncertainty","first-both","forced",
       "impact","hybrid")
ALL=(*FIXED,"learned","linear","mixed","permuted","remove-products","memory",
     *("update-"+str(t) for t in range(2,7)))


def check(ok,why):
    if not ok:
        raise ValueError(why)


def registered(study):
    if not study:
        return DEVSEED
    lock=runpy.run_path(str(ROOT/"tools/tile_lock.py"))
    return lock["registered"]()


def inventory(study):
    labels=("rotor","cross") if study else ("line","ball")
    cases=[f"{f}-{i:02d}" for f in labels for i in range(32 if study else 4)]
    records=[k+".json" for k in SHORT]
    records+=["catalog/manifest.json","logs/registry.json","logs/setup.json"]
    for part,items in (("catalog",cases),("logs",ALL if study else FIXED)):
        records.extend(part+"/"+key+suffix for key in items for suffix in (".json","-time.json"))
    return sorted(records)


def valid(payload):
    obj=json.loads(payload)
    exact=(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    check(payload==exact and not re.search(rb"[/\\@]|https?:|hf_|gh[pousr]_",payload),"record format")
    return obj


def contents(archive,study):
    check(archive.namelist()==inventory(study) and
          sum(f.file_size for f in archive.infolist())<=64*1024**2,"archive inventory")
    for key in archive.namelist():
        valid(archive.read(key))
    # ZipPath also presents implicit directories. Inspect the actual members first.
    return ZPath(archive)


def pack(inputs,logs,prefix,study,target):
    seed=registered(study)
    book={"catalog":inputs,"logs":logs}
    parts={}
    for name in inventory(study):
        kind,slash,end=name.partition("/")
        p=book[kind]/end if slash else Path(str(prefix)+name)
        check(p.is_file() and not p.is_symlink(),"missing record "+name)
        parts[name]=p.read_bytes()
        row=valid(parts[name])
        if name in ("certificate.json","checked.json","report.json","verdict.json",
                    "catalog/manifest.json","logs/registry.json"):
            check(row["seed"]==seed,"different study")
    identity=json.loads(parts["overlap.json"])
    verdict=json.loads(parts["verdict.json"])
    check(verdict["identity"]==sha256(parts["overlap.json"]).hexdigest() and
          verdict["summary"]==sha256(parts["report.json"]).hexdigest() and
          identity["origin"]==sha256(parts["certificate.json"]).hexdigest(),"unbound decision")
    mem=BytesIO()
    with ZipFile(mem,"w") as out:
        for key,data in sorted(parts.items()):
            item=ZipInfo(key,(2026,12,27,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            out.writestr(item,data,compress_type=ZIP_DEFLATED,compresslevel=8)
    with ZipFile(mem) as z:
        contents(z,study)
        check(all(z.read(n)==p for n,p in parts.items()),"readback")
    target.parent.mkdir(exist_ok=True,parents=True)
    if not target.exists():
        with target.open("xb") as writer:
            writer.write(mem.getvalue())
    with ZipFile(target) as stored:
        contents(stored,study)
        check(all(stored.read(n)==p for n,p in parts.items()),"existing results differ")
    print(target.name,len(parts),"members",target.stat().st_size,"bytes",
          sha256(target.read_bytes()).hexdigest(),flush=True)


def verify(target,study,oracle,replay):
    seed=registered(study)
    def load(name):
        return runpy.run_path(str(ROOT/"verification"/("tile_"+name+".py")))
    a,b,c,d=map(load,("catalog","panel","results","identity"))
    with ExitStack() as stack:
        def open_verified(path,full):
            return contents(stack.enter_context(ZipFile(path)),full)
        root=open_verified(target,study)
        earlier=open_verified(DEV,False)/"catalog" if study else None
        def same(key,value):
            check(a["token"](value)==a["token"](a["parse"](root/(key+".json"))),
                  "different "+key)
        src=root/"catalog"
        folder=root/"logs"
        receipt,_=a["verify"](src,oracle,seed)
        same("certificate",receipt)
        overlaps=d["audit"](receipt,src,earlier)
        same("overlap",overlaps)
        print(overlaps["overlap"],flush=True)
        panel=b["verify"](folder,src,root/"certificate.json",replay)
        same("checked",panel)
        verdict=c["audit"](receipt,panel,folder,c["parse"](root/"report.json"),overlaps)
        same("verdict",verdict)
        print(panel["states"],"states",verdict,flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["pack","verify"])
    p.add_argument("--study",action="store_true")
    for f in ("inputs","logs","prefix","target","oracle","replay"):
        p.add_argument("--"+f,type=Path)
    a=p.parse_args()
    target=a.target or (FOLDER/"study.zip" if a.study else DEV)
    if a.action=="pack":
        check(a.inputs and a.logs and a.prefix,"provide --inputs, --logs and --prefix")
        pack(a.inputs,a.logs,a.prefix,a.study,target)
    else:
        check(a.oracle and a.replay,"provide --oracle and --replay")
        verify(target,a.study,a.oracle,a.replay)
