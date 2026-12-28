"""Bind the first panel attempt to the verified first protocol revision.

Only registration contacts the existing origin. Subsequent verification
uses the recorded receipt and the original, non-shallow repository history.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import subprocess

ROOT = Path("results/reduction")
MANIFEST = ROOT/"inputs.txt"
SEED = ROOT/"seed.txt"
RECEIPT = ROOT/"registration.json"
JOURNAL = ROOT/"attempt.jsonl"
ORIGIN = "https://github.com/nazeeh111/AlgoFoundry.git"
REF = "refs/heads/main"
PLAN = "docs/reduction-plan.md"


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def require(test, why):
    if not test:
        raise ValueError(why)


def git(*args):
    return subprocess.check_output(["git", *args]).decode().strip()


def snapshot(first):
    files = [str(MANIFEST), *MANIFEST.read_text().splitlines()]
    require(files[1:] == sorted(set(files[1:])) and {PLAN, "tools/reduction_lock.py",
            "model/cancellation.json", "bench/reduction_panel.py", "verification/reduction_panel.py"}
            <= set(files), "protocol dependency list")
    checks = {}
    for name in files:
        p = Path(name)
        require(p.as_posix() == name and not p.is_absolute() and re.fullmatch(r"[\w./-]+",name)
                and not any(t.startswith(".") for t in p.parts) and p.is_file()
                and p.parts[0] in ("algofoundry","bench","docs","model","results","tests",
                                    "tools","verification")
                and not any(t.is_symlink() for t in (p,*p.parents)), "manifest path")
        checks[name] = sha256(p.read_bytes()).hexdigest()
    require(set(git("ls-tree", "-r", "--name-only", first, "--", *files).splitlines()) == set(files),
            "previously untracked file")
    require(not git("diff", "--name-only", first, "--", *files), "changed frozen input")
    return checks


def validate(seed, first, data, checks):
    require(re.fullmatch(r"[0-9a-f]{40}", seed) and seed == first, "wrong first protocol commit")
    wanted = {"branch": REF, "origin": ORIGIN, "remote": first, "local": first,
              "files": checks, "protocol": PLAN}
    require(data == canonical(wanted), "registration mismatch")


def history():
    first = git("log", "--diff-filter=A", "--format=%H", "HEAD", "--", PLAN)
    require(re.fullmatch(r"[0-9a-f]{40}",first) and
            git("rev-parse", "--is-shallow-repository") == "false", "need full protocol history")
    seed = SEED.read_text().strip()
    validate(seed, first, RECEIPT.read_bytes(), snapshot(first))
    return first


def register():
    require(not any(p.exists() for p in (SEED, RECEIPT, JOURNAL, ROOT/"study.json", ROOT/"history.zlib")),
            "registration or observations already present")
    require(git("branch","--show-current") == "main"
            and git("rev-parse", "--abbrev-ref", "@{upstream}") == "origin/main"
            and git("remote","get-url","--all","origin") == ORIGIN
            and git("remote","get-url","--push","--all","origin") == ORIGIN, "unexpected branch or origin")
    head = git("rev-parse","HEAD")
    first = git("log", "--diff-filter=A", "--format=%H", "HEAD", "--", PLAN)
    require(first == head == git("rev-parse","origin/main"), "protocol tip required")
    checks = snapshot(first)
    remote = git("ls-remote","--exit-code","origin",REF)
    require(remote == head+"\t"+REF, "remote differs")
    receipt = canonical(dict(origin=ORIGIN, branch=REF, local=head, remote=remote.split()[0],
                             files=checks, protocol=PLAN))
    validate(head, first, receipt, checks)
    with RECEIPT.open("xb") as f:
        f.write(receipt)
    with SEED.open("x") as f:
        f.write(head+"\n")
    require(history() == head, "failed readback")


@contextmanager
def attempt(seed, file=JOURNAL):
    """A kill leaves the last complete entry. Never overwrite a partial trial."""
    with file.open("xb") as out:
        def emit(entry):
            out.write(canonical(entry))
            out.flush()
            os.fsync(out.fileno())
        emit(["begin",seed])
        try:
            yield emit
        except BaseException as error:
            emit(["interrupted",type(error).__name__])
            raise
        else:
            emit(["end",seed])


def check_journal(seed, source):
    steps = [["begin",seed]]
    for case in source["inputs"]:
        steps.append(["spec",case[0],sha256(canonical(case)).hexdigest()])
        receipt = source["histories"][case[0]]
        steps.append(["solved",case[0],sha256(canonical(receipt)).hexdigest()])
    steps.append(["end",seed])
    require(JOURNAL.read_bytes() == b"".join(map(canonical, steps)), "incomplete first run")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("register", "verify"))
    args = p.parse_args()
    if args.mode == "register":
        register()
    print(history())
