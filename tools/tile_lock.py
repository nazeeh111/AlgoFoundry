"""Bind a prospective transfer test to the first main commit of its protocol.

Only register contacts the project's existing origin. check works offline.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess

ROOT=Path("results/tiles")
PROTOCOL="docs/tiles-plan.md"
LIST=ROOT/"dependencies.txt"
URL="https://github.com/nazeeh111/AlgoFoundry.git"
REF="refs/heads/main"


def check(ok,why):
    if not ok:
        raise ValueError(why)


def files():
    names=LIST.read_text().splitlines()
    check(names==sorted(set(names)) and {PROTOCOL,"tools/tile_lock.py","model/committee.json",
          "results/tiles/development.zip","bench/tile_panel.py","bench/tile_catalog.py",
          "bench/tile_actor.cpp","verification/tile_results.py","verification/tile_panel.py",
          "verification/tile_catalog.py","verification/tile_counts.cpp"}<=set(names),"inventory")
    for name in names:
        p=Path(name)
        check(not p.is_absolute() and p.as_posix()==name and p.parts[0] in
              ("algofoundry","model","results","tests","docs","bench","verification","tools","src")
              and all(not t.startswith(".") for t in p.parts)
              and re.fullmatch(r"[\w./-]+",name) and p.is_file() and
              not any(q.is_symlink() for q in (p,*p.parents)),"invalid input "+name)
    return [str(LIST),*names]


def snapshot(seed):
    check(re.fullmatch("[a-f0-9]{40}",seed),"revision")
    # One digest of an unambiguous ordered list keeps the receipt small.
    names=files()
    digest=sha256()
    for key in names:
        digest.update(key.encode()+b"\0"+sha256(Path(key).read_bytes()).digest())
    return dict(seed=seed,origin=URL,branch=REF,inputs=len(names),digest=digest.hexdigest())


def records(seed):
    return {ROOT/"seed.txt":(seed+"\n").encode(),ROOT/"registration.json":
            (json.dumps(snapshot(seed),sort_keys=True,indent=2)+"\n").encode()}


def registered():
    f=ROOT/"seed.txt"
    check(f.is_file(),"the public seed has not been registered")
    seed=f.read_text().strip()
    for path,expected in records(seed).items():
        check(not path.is_symlink() and path.read_bytes()==expected,"changed lock input or seed")
    return seed


def git(*args):
    return subprocess.check_output(["git",*args]).decode().strip()


def history(seed):
    check(git("log","--diff-filter=A","--format=%H","HEAD","--",PROTOCOL)==seed,
          "not the first protocol commit, or incomplete history")
    names=files()
    check(not git("diff","--name-only",seed,"--",*names),"protocol changed since registration")
    tracked=git("ls-tree","-r","--name-only",seed,"--",*names).splitlines()
    check(set(tracked)==set(names),"untracked lock input")


def register():
    check(git("branch","--show-current")=="main" and
          git("rev-parse","--abbrev-ref","--symbolic-full-name","@{upstream}")=="origin/main"
          and git("remote","get-url","--all","origin")==URL and
          git("remote","get-url","--push","--all","origin")==URL,"unexpected repository or branch")
    seed=git("rev-parse","HEAD")
    history(seed)
    check(git("ls-remote","--exit-code","origin",REF)==seed+"\t"+REF and
          git("rev-parse","origin/main")==seed,"the protocol is not the verified main tip")
    items=records(seed)
    for path,buf in items.items():
        check(not path.is_symlink() and (not path.exists() or path.read_bytes()==buf),"existing receipt")
    for path,buf in items.items():
        if not path.exists():
            with path.open("xb") as f:
                f.write(buf)
    return registered()


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["register","history","check","inventory"])
    mode=p.parse_args().mode
    if mode=="inventory":
        print(snapshot("0"*40)["inputs"])
    else:
        seed=register() if mode=="register" else registered()
        if mode=="history":
            history(seed)
        print(seed)
