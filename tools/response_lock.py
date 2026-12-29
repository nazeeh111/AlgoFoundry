"""History and one-attempt log for the calibration-policy transfer panel."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import subprocess

ROOT = Path("results/response-test")
INPUTS = ROOT/"inputs.txt"
SEED = ROOT/"seed.txt"
RECEIPT = ROOT/"registration.json"
JOURNAL = ROOT/"attempt.jsonl"
PLAN = "docs/response-plan.md"
CHECKPOINT = "9587099ae411497550946f9781941c83469c2f3d"
ORIGIN = "https://github.com/nazeeh111/AlgoFoundry.git"
BRANCH = "refs/heads/main"


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",", ":"),allow_nan=False)+"\n").encode()


def digest(x):
    return sha256(canonical(x)).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(*argv):
    return subprocess.check_output(["git",*argv]).decode().strip()


def first(path):
    rev = git("log","--format=%H","--diff-filter=A","HEAD","--",str(path))
    require(re.fullmatch(r"[a-f0-9]{40}",rev), "expected one creation of "+str(path))
    return rev


def manifest(plan):
    require(git("rev-parse","--is-shallow-repository")=="false", "need non-shallow history")
    require(git("rev-parse",plan+"^")==CHECKPOINT, "must follow the trained checkpoint")
    require(INPUTS.is_file() and not INPUTS.is_symlink(),"missing roster")
    names = INPUTS.read_text().splitlines()
    require(names==sorted(set(names)) and {PLAN, "tools/response_lock.py", "bench/response_panel.py",
            "bench/response_methods.py", "model/response.json","results/response/training.zlib",
            "verification/response_panel.py","verification/response_oracle.py",
            "algofoundry/response_search.py"} <= set(names), "input roster")
    out = {}
    for name in [str(INPUTS),*names]:
        file = Path(name)
        require(name not in out and file.as_posix()==name and re.fullmatch(r"[\w./-]+", name)
                and not file.is_absolute() and all(not x.startswith(".") for x in file.parts)
                and file.parts[0] in ("algofoundry","bench","docs","tools","verification",
                                      "model","results","tests")
                and file.is_file() and file.resolve()==Path.cwd()/file,"nonlocal input")
        out[name] = sha256(file.read_bytes()).hexdigest()
    require(set(git("ls-tree","-r","--name-only",plan,"--",*out).splitlines())==set(out),
            "uncommitted benchmark inputs")
    require(not git("diff","--name-only",plan,"--",*out),"input drift")
    trained = ["model/response.json","results/response/training.zlib","algofoundry/response_search.py",
               "bench/response_train.py","verification/response_oracle.py"]
    require(not git("diff","--name-only",CHECKPOINT,plan,"--",*trained),"changed teacher")
    return out


def receipt(plan):
    return canonical(dict(protocol=PLAN, checkpoint=CHECKPOINT, origin=ORIGIN,
                          ref=BRANCH, remote=plan, revision=plan, files=manifest(plan)))


def remote(expected):
    require(git("remote","get-url","--all","origin")==ORIGIN and
            git("remote","get-url","--push","--all","origin")==ORIGIN and
            git("branch","--show-current")=="main" and
            git("rev-parse","--abbrev-ref","@{upstream}")=="origin/main"
            and git("rev-parse","origin/main")==expected,"remote or branch changed")
    require(git("ls-remote","--exit-code","origin",BRANCH)==expected+"\t"+BRANCH,
            "unexpected remote revision")


def register():
    require(set(ROOT.iterdir())=={INPUTS},"already registered or observed")
    plan = first(PLAN)
    require(plan == git("rev-parse","HEAD"),"protocol tip")
    remote(plan)
    blob = receipt(plan)
    with RECEIPT.open("xb") as f:
        f.write(blob)
    with SEED.open("x") as f:
        f.write(plan+"\n")
    require(SEED.read_text()==plan+"\n" and RECEIPT.read_bytes()==blob,"registration readback")
    return plan


def history(creating=False):
    plan = first(PLAN)
    revision = first(SEED)
    require(first(RECEIPT)==revision and git("rev-parse",revision+"^")==plan and
            git("diff","--name-only",plan,revision).splitlines()==[str(RECEIPT),str(SEED)],
            "separate public registration required")
    require(SEED.read_text()==plan+"\n" and RECEIPT.read_bytes()==receipt(plan)
            and not git("diff","--name-only",revision,"--",str(SEED),str(RECEIPT)),
            "unrecognized registration")
    if creating:
        require(set(ROOT.iterdir())=={INPUTS,RECEIPT,SEED},"refuse to overwrite an attempt")
        require(git("rev-parse","HEAD")==revision,"registration tip")
        remote(revision)
    return plan


@contextmanager
def attempt(seed, path=JOURNAL):
    with path.open("xb") as out:
        def emit(event):
            out.write(canonical(event))
            out.flush()
            os.fsync(out.fileno())
        emit(["start",seed])
        try:
            yield emit
        except BaseException as error:
            emit(["failure",type(error).__name__])
            raise
        else:
            emit(["complete",seed])


def verify_events(seed, records, journal=JOURNAL):
    expected = [["start",seed]]
    for spec, result in records:
        expected += [["input", spec[0], digest(spec)], ["result", spec[0], digest(result)]]
    expected.append(["complete",seed])
    require(journal.read_bytes()==b"".join(map(canonical,expected)),"incomplete or changed attempt")


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("register","verify"))
    print(register() if parser.parse_args().mode=="register" else history())
