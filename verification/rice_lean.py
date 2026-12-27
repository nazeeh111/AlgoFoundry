"""Check the Lean statements behind the Rice continuation theorem."""
from argparse import ArgumentParser
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile

NAMES=set(("sameThreshold thresholdComplete merge nextDigit difference descending decreasing priceStep "
           "optimum addLetters thresholdReadout equivalent oneSymbol realize capacity transport "
           "inRange correct boundTail everyTail leastStates addDigits padded jointStates").split())


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def run(lean):
    source=Path("formal").resolve()
    require((source/"lean-toolchain").read_text().strip()=="leanprover/lean4:v4.19.0","toolchain pin")
    exe=shutil.which(lean)
    require(exe,"provide the Lean 4.19.0 compiler with --lean")
    exe=str(Path(exe).absolute())
    Path("build").mkdir(exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix="rice-proof.",dir="build")).resolve()
    def call(*args,success=True):
        r=subprocess.run([exe,*args],text=True,cwd=source,stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT,env=dict(os.environ,LEAN_PATH=str(work)))
        require((r.returncode==0)==success,r.stdout[-3000:])
        return r.stdout
    version=call("--version")
    require("version 4.19.0," in version,"wrong Lean version")
    print(version,end="",flush=True)
    report=call("-j1","-o",str(work/"Rice.olean"),"Rice.lean")
    used={}
    for row in report.splitlines():
        r=re.fullmatch(r"'Rice\.(\w+)' (?:depends on axioms: \[(.+)\]|does not depend on any axioms)",row)
        require(r and r[1] not in used,"Lean diagnostic "+row)
        names=set(r[2].split(", ")) if r[2] else set()
        require(names<={"propext","Classical.choice","Quot.sound"},"unapproved dependency "+row)
        used[r[1]]=names
    require(set(used)==NAMES and len(NAMES)==24,"incomplete declarations")
    print(report,end="",flush=True)
    # Choosing the larger member of a price tie invalidates the conclusion.
    bad=work/"Higher.lean"
    bad.write_text("import Rice\nexample : Rice.choose 1 [2] 1 = 1 := by decide\n")
    message=call("-j1",str(bad),success=False)
    require("decide" in message and "false" in message.lower(),message)
    print("Rejected the wrong answer on a one-symbol tie.",flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--lean",default="lean")
    run(**vars(p.parse_args()))
