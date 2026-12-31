"""Bind the measurement study to its first published source and training state."""
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.quiet_lock import active, check, digest, first, git, line

PARENT = "aafec9f59d4de181f8345c11783a7957fa06c83c"
ROOT = Path("results/field")
PLAN = "docs/field-trial.md"
LIST = ROOT/"inputs.txt"
EXPOSED = ROOT/"exposed.zlib"
REG = ROOT/"registration.json"
RECORD = ROOT/"observations.zlib"
SUMMARY = ROOT/"totals.json"
LOCAL = Path("work/field/measurements.rows")


def receipt(h):
    paths = LIST.read_text().splitlines()
    check(paths == sorted(set(paths)) and {PLAN, str(LIST), str(EXPOSED),
          "model/quiet-field.zlib", "bench/field_run.py", "tools/field_lock.py",
          "verification/field.py"} <= set(paths), "incomplete inventory")
    entries = {}
    for name in paths:
        p = Path(name)
        check(name == p.as_posix() and not name.startswith((".", "/", "work/")) and
              ".." not in p.parts and p.is_file() and p.resolve() == Path.cwd()/p, "bad input")
        entries[name] = digest(p.read_bytes())
    return dict(source=PARENT, plan=h, seed=h, inputs=entries)


def offline():
    data = REG.read_bytes()
    h = json.loads(data)["plan"]
    check(re.fullmatch("[0-9a-f]{40}", h) and data == line(receipt(h)), "protocol drift")
    return h


def plan():
    h = first(PLAN)
    check(h == first(LIST) == first(EXPOSED) and git("rev-parse", h+"^") == PARENT,
          "unexpected predecessor")
    paths = list(receipt(h)["inputs"])
    check(git("ls-tree", "-r", "--name-only", h, "--", *paths).splitlines() == paths and
          not git("diff", "--name-only", h, "--", *paths), "modified inputs")
    return h


def register():
    check(set(ROOT.iterdir()) == {LIST, EXPOSED} and not LOCAL.exists(), "already started")
    h = plan()
    active(h)
    with REG.open("xb") as stream:
        stream.write(line(receipt(h)))
    check(offline() == h, "registration mismatch")
    return h


def history(writing=False):
    h = plan()
    r = first(REG)
    check(git("rev-parse", r+"^") == h and git("diff", "--name-only", h, r) == str(REG)
          and not git("diff", "--name-only", r, "--", REG) and offline() == h,
          "need an unchanged registration-only revision")
    if writing:
        active(r)
        check(set(ROOT.iterdir()) == {LIST, EXPOSED, REG}, "previous observations")
    elif git("ls-files", "--", RECORD):
        j = first(RECORD)
        check(first(SUMMARY) == j and git("rev-parse", j+"^") == r and
              not git("diff", "--name-only", j, "--", RECORD, SUMMARY), "observation drift")
    return h, r


if __name__ == "__main__":
    check(sys.argv[1:] in ([], ["--register"]), "unexpected arguments")
    print(register() if sys.argv[1:] else history())
