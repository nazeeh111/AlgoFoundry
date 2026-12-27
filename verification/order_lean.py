"""Check abstract teaching implications and bind their arithmetic to the release.

Run the independent numerical audit first. This command does not formally
verify the solver or measured observations.
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import tempfile


def require(ok,msg):
    if not ok:
        raise RuntimeError(msg)


def load(name):
    return json.loads(Path("results",name+".json").read_bytes())


def binding(wrong=False):
    record = load("teaching-order")
    c = record["certificate"]
    a = load("teaching-order-check")
    chosen = len(c["selected"])
    require(a["minimum"] == chosen == c["size"] == 30 and
            c["special"] == [a["mandatory"]] and len(c["screened"]) == a["eligible"] == 267,
            "teaching set disagrees with its independent certificate")
    take = chosen - len(c["special"]) - int(wrong)
    lines = ["import TeachingOrder", "open TeachingOrder", "namespace Measured"]
    for i,(key,name) in enumerate((("lower","full"),("excluded","omitted"))):
        row = c[key]
        val, cap, anchor = (row[k] for k in ("value","cap_sum","anchor"))
        require(all(type(v) is int and v>0 for v in (val,cap,anchor)), "arithmetic fields")
        require(val-cap-anchor == a["unit_gaps"][i] == row["gap"], "discount accounting")
        lines.append(f"theorem {name} (n : Int) (h : {val} - {cap} - {anchor} < n) : "
                     f"{chosen+i} ≤ n := by omega")
        lines.append(f"#print axioms {name}")
    require(c["rival_cap"] < c["delayed"] and c["old_cap"] < c["delayed"],"delayed comparison")
    require(len(a["margins"]) == len(c["corners"]) == 3, "unrecognized response")
    for i,item in enumerate(c["corners"]):
        value = item["best"]
        rival = item["rival_with_special"]
        require(all(type(v) is int and v>0 for v in (value,rival)), "positive bound required")
        require(value + 3 + 2*(chosen-1) == a["replay"][i]["loss"] and
                rival + 3*(chosen-1) - a["replay"][i]["loss"] == a["margins"][i],
                "unmatched corner")
        # Supply the exact strict inequalities required by 'repaired'.
        lines.append(f"theorem corner{i} : ({value} : Int) + 3 + 2*{take} < "
                     f"{rival} + 3*{take} ∧ ({value} : Int) + 3 + 2*{take} < 4850 := by decide")
        lines.append(f"#print axioms corner{i}")
    lines.append("end Measured")
    return "\n".join(lines)+"\n"


def declarations(output, expected):
    names = set()
    for line in output.splitlines():
        m = re.fullmatch(r"'([^']+)' (?:depends on axioms: \[(.+)\]|does not depend on any axioms)",line)
        if m:
            used = set() if m[2] is None else set(m[2].split(", "))
            require(used <= {"propext","Quot.sound"}, "unapproved dependency on "+line)
            names.add(m[1])
    require(names == expected and not any(s in output for s in ("warning:", "error:", "sorry")),
            "unexpected proof inventory or diagnostics\n"+output[-2000:])
    print(output,end="",flush=True)


def run(lean):
    binary = shutil.which(lean)
    require(binary,"install the pinned Lean 4.19.0 compiler or supply --lean")
    binary = str(Path(binary).absolute())
    base = Path("formal").resolve()
    require((base/"lean-toolchain").read_text().strip()=="leanprover/lean4:v4.19.0","compiler pin")
    build = Path("build").resolve()
    build.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="order-lean.",dir=build))
    print("Compiled proof artifacts",dest,flush=True)
    def call(*args,expected=True):
        r = subprocess.run([binary,*args],cwd=base,env=dict(os.environ,LEAN_PATH=str(dest)),
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        require((r.returncode == 0)==expected, r.stdout[-2200:] or "unexpected status")
        return r.stdout
    version = call("--version")
    require("version 4.19.0," in version, "unexpected Lean version")
    print(version,end="",flush=True)
    abstract = call("-j1","-o",str(dest/"TeachingOrder.olean"),"TeachingOrder.lean")
    declarations(abstract,{"TeachingOrder."+k for k in
        ("interval","canonical","oneRow","attainable","discount","teachingFloor","repaired","transfer")})
    checked = dest/"Bound.lean"
    checked.write_text(binding())
    declarations(call("-j1",str(checked)),{"Measured."+k for k in
        ("full","omitted","corner0","corner1","corner2")})
    rejected = dest/"Tie.lean"
    rejected.write_text(binding(True))
    message = call("-j1",str(rejected),expected=False)
    require("decide" in message and "false" in message.lower(), message[-1000:])
    print("Rejected the strict inequalities with only 28 screened rows.",flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--lean",default="lean")
    run(p.parse_args().lean)
