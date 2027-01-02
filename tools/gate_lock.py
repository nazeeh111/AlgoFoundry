"""Read-only integrity and Git chronology checks for the numerical transfer trial."""
from hashlib import sha256
from pathlib import Path
import json
from subprocess import check_output
import sys

PLAN = Path("results/gates/plan.json")
RECEIPT = Path("results/gates/observation.json")
OUT = ("model/gate-images.zlib", "results/gates/assessment.json",
       "results/gates/choices.zlib", "results/gates/costs.json")


def need(v, failure):
    if not v:
        raise ArithmeticError(failure)


def read_manifest():
    data = json.loads(PLAN.read_bytes())
    need(set(data) == {"design", "inputs"} and data["design"] == 1, "unknown manifest")
    mapping = data["inputs"]
    need(not set(mapping).intersection(OUT) and "tools/gate_lock.py" in mapping and
         "docs/gate-plan.md" in mapping and "bench/gate_protocol.py" in mapping,
         "incomplete study")
    for file, digest in mapping.items():
        p = Path(file)
        need(not p.is_absolute() and ".." not in p.parts and p.resolve() == Path.cwd()/p,
             "paths are project-relative")
        need(sha256(p.read_bytes()).hexdigest() == digest, ("changed input", p))
    return mapping


def receipt():
    data = json.loads(RECEIPT.read_bytes())
    need(data["manifest"] == sha256(PLAN.read_bytes()).hexdigest(), "plan mismatch")
    need(sorted(data["first"]) == list(OUT), "different outputs")
    for file, digest in data["first"].items():
        need(sha256(Path(file).read_bytes()).hexdigest() == digest, ("altered result", file))
    return data


def git(*args):
    return check_output(["git", *map(str, args)])


def history():
    data = receipt()

    def first(path):
        commits = git("log", "--diff-filter=A", "--format=%H", "--", path).decode().split()
        need(len(commits) == 1, ("not a unique addition", path))
        return commits[0]
    plan, result = first(PLAN), first(RECEIPT)
    need(plan == data["plan"] and git("rev-parse", result+"^").strip().decode() == plan,
         "plan must immediately precede results")
    for key in (*read_manifest(), PLAN):
        need(git("show", plan+":"+str(key)) == Path(key).read_bytes(), ("wrong plan file", key))
    for key in (*OUT, RECEIPT):
        need(first(key) == result and git("show", result+":"+str(key)) == Path(key).read_bytes(),
             ("wrong initial outcome", key))
    return plan, result


if __name__ == "__main__":
    print("Verified protocol inputs", len(read_manifest()))
    if "--history" in sys.argv:
        print("Consecutive Git revisions", *history())
    elif "--inputs" not in sys.argv:
        print("First observation on plan", receipt()["plan"])
