"""Pack the measured tie audit only. Do not include private resumability files."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json
import re


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encode(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True, allow_nan=False)+"\n").encode()


def names(keys):
    require(len(keys)==len(set(keys))==960 and all(re.fullmatch(
        r"(ray|moment)-[0-3]-[5-9]-[0-7]-(uniform|unequal|shift)", k) for k in keys), "instrument list")
    return [("tie-run/ties/"+k+".json", "tie-times/ties/"+k+".json") for k in keys]+[
        ("tie-run/tie-groups.json", "tie-times/tie-total.json")]


def read(root, name):
    p = root/name
    require(not any(f.is_symlink() for f in [p, *p.parents]) and
            p.is_file() and p.stat().st_size<1_000_000, "unexpected file")
    buf = p.read_bytes()
    doc = json.loads(buf)
    require(buf==encode(doc) and not any(b in buf for b in
            (b"/", b"http", b"hf_", b"ghp_", b"gho_", b"@", b"\\\\")), "noncanonical measurement")
    return doc


def pack(root, base):
    with ZipFile(base/"cases.zip") as source:
        data = source.read("source/inputs.json")
        require((root/"source/inputs.json").read_bytes()==data, "statement mismatch")
        cases = json.loads(data)
    require(cases["seed"]==(base/"seed.txt").read_text().strip(), "seed mismatch")
    for name in ("check.json", "scores.json"):
        require((root/name).read_bytes()==(base/name).read_bytes(), "different primary panel")
    receipt = read(root, "tie-check.json")
    keys = [x["key"] for x in cases["tasks"]]
    archive = BytesIO()
    with ZipFile(archive, "w") as out:
        for record,timing in names(keys):
            item = read(root, record)
            metric = read(root, timing)
            if "/ties/" in record:
                require(set(item)=={"cells","features","intervals","key","loss","prices","source"}
                        and record=="tie-run/ties/"+item["key"]+".json", "bad measurement")
            else:
                require(set(item)=={"cases","groups","models","registry","seed"} and
                        sha256(encode(item)[:-1]).hexdigest()==receipt["root"], "different audit")
            require(set(metric)=={"checksum","compute"} and set(metric["compute"])=={"cpu","wall"}
                    and metric["checksum"]==sha256(encode(item)).hexdigest(), "clock mismatch")
            for k,row in ((record,item), (timing,metric)):
                info = ZipInfo(k, (2026,12,27,0,0,0))
                info.create_system = 3
                info.external_attr = 0o100644<<16
                out.writestr(info, encode(row), compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(archive) as test:
        inventory = [x for pair in names(keys) for x in pair]
        require(test.namelist()==inventory and
                all(test.read(n)==(root/n).read_bytes() for n in inventory), "pack readback")
    for file,payload in (("windows.zip",archive.getvalue()),("tie-check.json",encode(receipt))):
        to = base/file
        if not to.exists():
            with to.open("xb") as f:
                f.write(payload)
        require(to.read_bytes()==payload, "changed release "+file)
        print(file, len(payload), sha256(payload).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--base", type=Path, default=Path("results/instruments"))
    pack(**vars(p.parse_args()))
