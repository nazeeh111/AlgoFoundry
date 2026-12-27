"""Bind an offline replay to the first public version of the coding protocol."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess

URL="https://github.com/nazeeh111/AlgoFoundry.git"
ROOT=Path("results/experiment-order")
PROTOCOL="docs/air-plan.md"
FILES=(PROTOCOL,"tools/air_lock.py","tools/check-order.sh","tools/order_records.py",
       "data/air/stations.zip","data/air/manifest.json","model/trial-order.json","src/rice.hpp",
       "bench/air_data.py","bench/air_oracle.py","bench/order_panel.py",
       "algofoundry/trial_priority.py","algofoundry/small_fit.py","algofoundry/center_fit.py",
       "algofoundry/air_chart.py","algofoundry/rice_codec.py","algofoundry/rice_summary.py",
       "verification/air_data.py","verification/air_frames.cpp","verification/order_panel.py",
       "verification/center_fit.py","verification/trial_queries.py","verification/trial_proofs.py",
       *(str(ROOT/(name+".json")) for name in
         ("train","fit","controls","pilot","pilot-check","pilot-proof","clock-check")))


def check(ok,why):
    if not ok:
        raise ValueError(why)


def snapshot(seed):
    check(re.fullmatch("[0-9a-f]{40}",seed),"invalid seed")
    return dict(seed=seed,repository=URL,ref="refs/heads/main",
                files={f:sha256(Path(f).read_bytes()).hexdigest() for f in FILES})


def verify(seed=None):
    public=(ROOT/"seed.txt").read_text().strip()
    check(seed is None or public==seed,"different public seed")
    doc=json.loads((ROOT/"registration.json").read_bytes())
    check(doc==snapshot(public),"different coding protocol, data, weights or implementation")
    return public


def git(*args):
    return subprocess.check_output(["git",*args]).decode().strip()


def check_history(seed):
    check(git("log","--format=%H","--diff-filter=A","HEAD","--",PROTOCOL)==seed,"protocol introduced elsewhere")
    # Git 2.54 rejects diff-filter on rev-list. The second public
    # commit records the corrected reader. All other inputs must be
    # byte-identical to the first, and verify() also binds this reader.
    changed=git("diff","--name-only",seed,"--",*FILES)
    check(changed=="tools/air_lock.py","unexpected registration difference")
    original=subprocess.check_output(["git","show",seed+":tools/air_lock.py"])
    check(sha256(original).hexdigest()=="f9ab480ae7dbf5f254a5bb46d91596ee6cb415a08ab6c0e0f8368b88c79b01f6","unexpected first reader")


def register():
    seed=git("rev-parse","HEAD")
    check_history(seed)
    row=git("ls-remote","--exit-code",URL,"refs/heads/main")
    check(row==seed+"\trefs/heads/main","registration revision is not the public main tip")
    registration=json.dumps(snapshot(seed),sort_keys=True,indent=2)+"\n"
    files={ROOT/"seed.txt":seed+"\n",ROOT/"registration.json":registration}
    for path,data in files.items():
        check(not path.exists() or path.read_text()==data,"do not replace the first receipt")
    for path,data in files.items():
        if not path.exists():
            with path.open("x") as f:
                f.write(data)
    print("Checked public registration",verify(seed))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("register","history","check"))
    mode=parser.parse_args().mode
    if mode=="register":
        register()
    else:
        public=verify()
        if mode=="history":
            check_history(public)
        print(public)
