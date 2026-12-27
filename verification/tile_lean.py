"""Check the arithmetic lemmas with Lean 4.19.0 using only Std."""
from argparse import ArgumentParser
from pathlib import Path
from subprocess import check_output
import re


def verify(exe):
    version=check_output([exe,"--version"],text=True)
    if "version 4.19.0," not in version:
        raise ValueError("expected Lean 4.19.0")
    required=set("balance rightParity heightPadding productDyadic twice charge roundCharge "
                 "squares capacityBound ratioCore staircase".split())
    file=Path("formal/Tiles.lean").resolve()
    output=check_output([exe,"-j1",str(file)],text=True)
    for row in output.splitlines():
        m=re.fullmatch(r"'Tiles\.(\w+)' (?:depends on axioms: \[(.+)\]|does not depend on any axioms)",row)
        if not m or m[1] not in required or (m[2] and
              set(m[2].split(", "))-{"propext","Quot.sound","Classical.choice"}):
            raise ValueError("unexpected diagnostic "+row)
        required.remove(m[1])
    if required:
        raise ValueError("missing declaration(s) "+str(required))
    print(version.strip())
    print("11 checked statements, ending with Tiles.staircase")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--lean",default="lean")
    verify(p.parse_args().lean)
