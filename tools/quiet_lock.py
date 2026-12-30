"""Pin the signed-to-symbolic experiment before drawing its test instruments."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess

ROOT = Path("results/quiet")
LIST = ROOT/"inputs.txt"
EXPOSED = ROOT/"exposed.json"
REG = ROOT/"registration.json"
JOURNAL = ROOT/"attempt.jsonl"
SUMMARY = ROOT/"summary.json"
PLAN = "docs/quiet-trial.md"
PARENT = "83cfe98d6590a451325b347ee8ca2558e00a3885"
ORIGIN = "https://github.com/nazeeh111/AlgoFoundry.git"
REF = "refs/heads/main"


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def line(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def digest(x):
    return sha256(x).hexdigest()


def git(*args):
    return subprocess.check_output(["git",*map(str,args)]).decode().strip()


def first(path):
    h = git("log","--diff-filter=A","--format=%H","HEAD","--",path)
    check(re.fullmatch("[0-9a-f]{40}",h), "expected one creation of "+str(path))
    return h


def active(h):
    check(git("remote","get-url","--all","origin")==ORIGIN and
          git("remote","get-url","--push","--all","origin")==ORIGIN and
          git("branch","--show-current")=="main" and
          git("rev-parse","--abbrev-ref","--symbolic-full-name","@{upstream}")=="origin/main",
          "different branch or origin")
    check(git("rev-parse","HEAD")==git("rev-parse","origin/main")==h and
          git("ls-remote","--exit-code","origin",REF)==h+"\t"+REF,"unconfirmed revision")
    check(not git("status","--porcelain","--untracked-files=no"),"tracked changes")


def receipt(h):
    names = LIST.read_text().splitlines()
    check(names==sorted(set(names)) and PLAN in names and str(LIST) in names,
          "invalid input inventory")
    manifest = {}
    for name in names:
        p = Path(name)
        check(name==p.as_posix() and not name.startswith((".","/","work/")) and
              ".." not in p.parts and p.is_file() and p.resolve()==Path.cwd()/p,"invalid input")
        manifest[name] = digest(p.read_bytes())
    return dict(plan=h,seed=h,source=PARENT,inputs=manifest)


def offline():
    entry = json.loads(REG.read_bytes())
    h = entry["plan"]
    check(re.fullmatch("[0-9a-f]{40}",h) and REG.read_bytes()==line(receipt(h)),"input drift")
    return h


def plan():
    h = first(PLAN)
    check(h==first(LIST) and git("rev-parse",h+"^")==PARENT,"unrecognized study")
    files = list(receipt(h)["inputs"])
    check(git("ls-tree","-r","--name-only",h,"--",*files).splitlines()==files and
          not git("diff","--name-only",h,"--",*files),"modified study")
    return h


def register():
    check(set(ROOT.iterdir())=={LIST,EXPOSED},"already registered or observed")
    h = plan()
    active(h)
    with REG.open("xb") as dest:
        dest.write(line(receipt(h)))
    check(offline()==h,"registration failed")
    return h


def history(recording=False):
    h = plan()
    revision = first(REG)
    check(git("rev-parse",revision+"^")==h and git("diff","--name-only",h,revision)==str(REG),
          "not a stand-alone registration")
    check(not git("diff","--name-only",revision,"--",REG) and offline()==h,"registration drift")
    if recording:
        active(revision)
    elif JOURNAL.exists() and git("ls-files","--",JOURNAL):
        result = first(JOURNAL)
        check(first(SUMMARY)==result and git("merge-base","--is-ancestor",revision,result)=="" and
              not git("diff","--name-only",result,"--",JOURNAL,SUMMARY),"changed observation")
    return h,revision


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--register",action="store_true")
    args = parser.parse_args()
    print(register() if args.register else history())
