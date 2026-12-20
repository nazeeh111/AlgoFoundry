"""Check pinned Lean proofs, exported checkpoint encodings and a false variant."""
from pathlib import Path
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile


def check(flag,reason):
    if not flag:
        raise ValueError(reason)


def decode(r,widths):
    rows=r["logits"]
    check(tuple(map(len,rows))==widths and all(math.isfinite(v) for row in rows for v in row),
          "nonfinite weight or shape")
    code=[row.index(max(row)) for row in rows]
    check(code==r["code"],"decoded program mismatch")
    return code


def read(name):
    return json.loads(Path(name).read_bytes())


def correspondence():
    w=(2,6,4,2,2,2,2,6)
    t=(6,4,2,2)
    first=decode(read("model/contrast.json"),w)
    check(first==[1,5,2,0,0,1,0,2],"first encoder")
    checks=[
        (read("model/second.json"),read("model/second-edits.json"),[1,1,2,0,0,1,0,2],[1,2,0,1]),
        (read("model/fold.json"),read("model/edits.json"),[0,3,2,0,0,1,0,3],[3,2,1,0]),
        (read("results/mini/rounds.json")["runs"]["101"]["second"]["versions"][-1],
         read("results/mini/selected.json"),[0,1,2,0,0,1,0,2],[1,2,0,1])]
    for src,dst,source,target in checks:
        check(decode(src,w)==source and decode(dst,t)==target,"released term differs")
        check(src["logits"][1:3]==dst["logits"][:2],"transition logits changed")
    print("Checkpoint argmax fields and three exact transfers checked",flush=True)


def bindings():
    """Translate decoded fields into concrete Lean terms in a separate module."""
    binary=[".low",".both",".parity",".either",".same",".high"]
    unary=[".low",".keep",".flip",".high"]
    bit=["false","true"]
    heads=[
        ("first",read("model/contrast.json"),None,None),
        ("learned",read("model/second.json"),read("model/second-edits.json"),"unlabeled"),
        ("small",read("results/mini/rounds.json")["runs"]["101"]["second"]["versions"][-1],
                  read("results/mini/selected.json"),"compact"),
        ("supervised",read("model/fold.json"),read("model/edits.json"),"labeled")]
    module=["import Accept","open Tally Acceptance"]
    for name,src,dst,theorem in heads:
        a,f,g,b0,b1,b2,b3,outer=decode(src,(2,6,4,2,2,2,2,6))
        term=f"(⟨{bit[a]}, {binary[f]}, {unary[g]}⟩ : Encoder)"
        module.append(f"example : Acceptance.{name} = {term} := rfl")
        tally=f"{b0}*p.1 + {b1}*p.2.1 + {b2}*p.2.2.1 + {b3}*p.2.2.2"
        if outer==2:
            readout="oddTwos"
            value=f"({tally}) % 2 == 1"
        elif outer==3:
            readout="anyTwos"
            value=f"decide (0 < {tally})"
        else:
            raise ValueError("no accepted readout for this checkpoint")
        module.append(f"example : Acceptance.{readout} = (fun p : Counts => {value}) := by funext p; simp [{readout}]")
        if dst is None:
            module.append(f"example : countLinks {term} m6 = countLinks {term} m10 := hiddenTie")
        else:
            op,u,x,y=decode(dst,(6,4,2,2))
            target=f"total {binary[op]} {unary[u]} {bit[x]} {bit[y]}"
            module.append(f"example (f : Forest) : Optimal f ({target} f) := Acceptance.{theorem} f")
            module.append(f"example : {readout} (countLinks {term} m6) ≠ {readout} (countLinks {term} m10) := by decide")
            module.append(f"example : {target} chain3 = 1 := by decide")
    return "\n".join(module)+"\n"


def check_bindings(run,dest,base):
    generated=Path(dest)/"Weights.lean"
    source=bindings()
    generated.write_text(source)
    run("-j1",str(generated))
    print("Lean checked decoded encoder fields, readouts, labels and theorem types",flush=True)
    # Compiling the same theorem on the compact encoder would not show that
    # the intended, independently trained encoder was actually checked.
    key="def learned : Encoder := ⟨true, .both, .flip⟩"
    alternate=(base/"Accept.lean").read_text()
    check(alternate.count(key)==1,"missing anchor mutation site")
    alternate=alternate.replace(key,key.replace("true","false")).replace("Acceptance","Altered")
    (Path(dest)/"Altered.lean").write_text(alternate)
    run("-j1","-o","Altered.olean","Altered.lean",directory=dest)
    bad=Path(dest)/"AlteredWeights.lean"
    bad.write_text(source.replace("import Accept\n","import Altered\n").replace("Acceptance","Altered"))
    rejected=run("-j1",str(bad),ok=False)
    check("learned" in rejected and ("type mismatch" in rejected.lower() or "rfl" in rejected),
          "wrong cause for rejecting a changed anchor: "+rejected[-700:])
    print("Semantically valid alternate proof rejected on the changed anchor bit",flush=True)


def verify(binary,out=None):
    correspondence()
    base=Path("formal").resolve()
    build=Path("build").resolve()
    build.mkdir(exist_ok=True)
    requested=(base/"lean-toolchain").read_text().strip()
    check(requested=="leanprover/lean4:v4.19.0","toolchain pin")
    executable=shutil.which(binary)
    if not executable:
        raise RuntimeError("install Lean 4.19.0 or pass --lean /path/to/lean")
    executable=os.path.abspath(executable)
    if out is None:
        dest=tempfile.mkdtemp(prefix="proof-",dir=build)
    else:
        out=Path(out).resolve()
        if out.exists():
            check(out.is_dir() and not any(out.iterdir()),"use an empty proof directory")
        else:
            out.mkdir(parents=True)
        dest=str(out)
    print("Compiled proof artifacts",dest,flush=True)
    env=dict(os.environ,LEAN_PATH=dest)
    def run(*args,ok=True,directory=base):
        result=subprocess.run([executable,*args],cwd=directory,env=env,text=True,
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if (result.returncode==0)!=ok:
            raise RuntimeError(result.stdout[-2800:])
        return result.stdout
    stamp=run("--version")
    check("version 4.19.0," in stamp,"wrong Lean release")
    print(stamp.strip(),flush=True)
    for name in ("Forest","Contrast","Accept"):
        log=run("-j1","-o",str(Path(dest)/(name+".olean")),name+".lean")
        check("sorry" not in log and "warning:" not in log and "error:" not in log,
              "proof diagnostics")
        print("checked",name,flush=True)
    audited={}
    for line in log.splitlines():
        m=re.fullmatch(r"'([^']+)' (?:depends on axioms: \[(.+)\]|does not depend on any axioms)",line)
        if m:
            names=[] if m[2] is None else m[2].split(", ")
            check(set(names)<={"propext","Quot.sound"},"unexpected dependency")
            audited[m[1]]=names
    expected={"Tally."+k for k in ["optimalScore","first_converse","misleading","comparison_to_optimum"]}
    expected|={"Acceptance."+k for k in ["teacherCertificate","hiddenTie","unlabeled","compact","labeled","wrongRule"]}
    check(set(audited)==expected,"incomplete axiom inventory")
    print(log,end="",flush=True)
    check_bindings(run,dest,base)
    false=Path(dest)/"FalseFork.lean"
    false.write_text("import Accept\nopen Tally\n"
                     "example : total .parity .flip true false Acceptance.fork3 = 1 := by decide\n")
    result=run("-j1",str(false),ok=False)
    check("evaluated to false" in result or "proposition" in result and "false" in result,
          "falsification did not fail on the proposition itself: "+result[-500:])
    print("Nearby false fork equality rejected",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--lean",default="lean")
    p.add_argument("--out",type=Path,help="empty directory for the checked modules")
    args=p.parse_args()
    verify(args.lean,args.out)
