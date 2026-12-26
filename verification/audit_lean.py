"""Compile the abstract audit lemmas and reject an overstrong arithmetic claim."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

NAMES={"exactStop","retained","rival","upper","combine","minimumSize"}


def verify(exe):
    if not shutil.which(exe):
        raise FileNotFoundError("Lean 4.19.0 is required for this optional check")
    tool=Path(shutil.which(exe)).absolute()
    if (Path("formal")/"lean-toolchain").read_text().strip()!="leanprover/lean4:v4.19.0":
        raise ValueError("wrong Lean pin")
    source=Path("formal/Audit.lean").read_text()
    root=Path("build")
    root.mkdir(exist_ok=True)
    path=Path(tempfile.mkdtemp(prefix="audit-lean-",dir=root)).resolve()
    def call(*args):
        return subprocess.run([tool,*args],cwd=path,env=dict(os.environ,LEAN_PATH=str(path)),
              text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    version=call("--version")
    if version.returncode or "version 4.19.0," not in version.stdout:
        raise ValueError("expected Lean 4.19.0")
    (path/"Audit.lean").write_text(source)
    result=call("-j1","-o","Audit.olean","Audit.lean")
    if result.returncode or "warning:" in result.stdout:
        raise ValueError(result.stdout)
    done=set()
    for line in result.stdout.splitlines():
        m=re.fullmatch(r"'TrialAudit\.([A-Za-z]+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)",line)
        if not m or (m[2] and not set(m[2].split(", "))<={"propext","Quot.sound"}):
            raise ValueError(line)
        done.add(m[1])
    if done!=NAMES:
        raise ValueError("missing declaration")
    print(result.stdout,end="")
    report=json.loads(Path("results/minimum-log/shorter-check.json").read_bytes())
    low=report["lower"]
    if (report["on_winners"],low["demand"],low["surplus"],low["price"])!=(870,108696,92653,40):
        raise ValueError("numerical interface changed")
    # The assumption would be feasible for 401 additional trials if the
    # upper allowance were increased by 3. Reject this nearby conclusion.
    bad=source.replace("≤ 92653","≤ 92656")
    if bad==source:
        raise ValueError("arithmetic test did not mutate the source")
    (path/"Weakened.lean").write_text(bad)
    neg=call("-j1","Weakened.lean")
    if not neg.returncode or "omega" not in neg.stdout or "error:" not in neg.stdout:
        raise ValueError("weakened numerical evidence not rejected as expected: "+neg.stdout[-400:])
    print("Six declarations checked. Raising the allowance to 92,656 breaks the bound.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean",default="lean")
    verify(p.parse_args().lean)
