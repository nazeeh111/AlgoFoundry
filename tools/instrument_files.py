"""Package *only* the measured JSONs of an instrument experiment.

This archive preserves per-file SHA receipts, including the separate
clock records. Readers compare file contents, never compression ratios.
"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import zipfile

TASK = r"(?:ray|moment)-[0-3]-[4-9]-[0-7]-(?:shift|unequal|uniform)\.json"
CASES = ("source/reference","clock/reference","panel/local","time/local")
EXTRA = ("source/inputs.json","panel/actors.json","time/actors.json")
COMMON = ("check","costs","scores","confirmed","retry","retry-check","retry-time")
LANG = ("frozen-check","frozen-scores","frozen-costs","frozen-confirmed")


def check(ok,message):
    if not ok:
        raise ValueError(message)


def legal(name,language):
    if language:
        return bool(re.fullmatch(r"(language|language-time)/language/\d{3}\.json",name)
                    or re.fullmatch(r"language-time/load-\d{3}\.json",name))
    return name in EXTRA or any(re.fullmatch(prefix+"/"+TASK,name) for prefix in CASES)


def emit(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    check(path.read_bytes()==data,"changed file "+str(path))


def decompress(data,language):
    with zipfile.ZipFile(BytesIO(data)) as z:
        names = z.namelist()
        check(0<len(names)==len(set(names))<=4000 and
              sum(r.file_size for r in z.infolist())<=128*1024**2,"archive inventory")
        check(all(legal(name,language) for name in names),"unexpected archive member")
        return {k:z.read(k) for k in names}


def collect(path,language):
    roots = ("language/language","language-time/language") if language else CASES
    files = []
    for name in roots:
        folder = path/name
        entries = sorted(folder.glob("*.json"))
        check(entries,"empty batch "+name)
        files.extend(entries)
    if language:
        files.extend(sorted((path/"language-time").glob("load-*.json")))
    else:
        files.extend(path/name for name in EXTRA)
    return {p.relative_to(path).as_posix():p.read_bytes() for p in files}


def process(base,work,method,language):
    target = base/("language.zip" if language else "cases.zip")
    if method=="pack":
        book = collect(work,language)
        check(all(legal(k,language) for k in book),"unknown records")
        stub = BytesIO()
        with zipfile.ZipFile(stub,"w") as z:
            for k,data in sorted(book.items()):
                info = zipfile.ZipInfo(k,(2026,12,27,0,0,0))
                info.create_system = 3
                info.external_attr = 0o100644<<16
                z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        check(decompress(stub.getvalue(),language)==book,"archive readback")
        emit(target,stub.getvalue())
        for name in LANG if language else COMMON:
            file = name+".json"
            emit(base/file,(work/file).read_bytes())
    else:
        book = decompress(target.read_bytes(),language)
        for name,data in book.items():
            emit(work/name,data)
        check(collect(work,language)==book,"extra file on extraction")
    print(target,len(book),sha256(target.read_bytes()).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("method",choices=("pack","unpack"))
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--language",action="store_true")
    process(**vars(p.parse_args()))
