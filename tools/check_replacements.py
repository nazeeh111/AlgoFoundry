"""Rebuild both historical controllers without changing the working tree.

Read only the specified revisions from the local object database. The
current Python verifier and its input archives must agree with the
pinned version. Timings and build hashes are new, machine-specific data.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import run,check_output
from tempfile import NamedTemporaryFile
import json
import os
import platform
import runpy

VERSIONS={"initial":"1964d6b051390ea8497bc93b47adf315cf184eb6",
          "strict":"0bbe9e109c1827922edee14b19a95cdc881f4736"}
SOURCES=("src/committee.hpp","src/replacements.hpp","bench/replacements.cpp")
HERE=Path(__file__).resolve().parents[1]


def check(ok,why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return sha256(data).hexdigest()


def git(*args):
    return check_output(["git",*args],env=dict(os.environ,GIT_NO_LAZY_FETCH="1"))


def read_blob(commit,name):
    return git("cat-file","blob",commit+":"+name)


def snapshot():
    # The Python code reaches into earlier experiment results to recreate
    # the history. Check all of the original verifier scripts and the
    # corresponding result archives at the time of this comparison.
    commit=VERSIONS["strict"]
    folders=("verification","results/experiment-order","results/centering")
    table={}
    names=git("ls-tree","-rz","--name-only",commit,"--",*folders)
    stream=[]
    for path in names.split(b"\0"):
        if not path:
            continue
        name=path.decode()
        if name.startswith("verification/") and not name.endswith(".py"):
            continue
        f=Path(name)
        check(f.resolve()==HERE/f and f.is_file(),"unsafe historical file")
        table[name]=sha(f.read_bytes())
        stream.append(path)
    # Compare bytes against Git objects in a single batch, independent
    # of assume-unchanged or sparse flags. Hash each original payload.
    buf=b"".join(commit.encode()+b":"+name+b"\n" for name in stream)
    from io import BytesIO
    records=BytesIO(run(["git","cat-file","--batch"],input=buf,stdout=-1,check=True,
                         env=dict(os.environ,GIT_NO_LAZY_FETCH="1")).stdout)
    for name in stream:
        _,kind,size=records.readline().split()
        original=sha(records.read(int(size)))
        check(kind==b"blob" and records.read(1)==b"\n","bad object stream")
        if name in (b"verification/committee_training.py",):
            # The stage-roster reader is never imported by this experiment.
            del table[name.decode()]
            continue
        check(original==table[name.decode()],"modified original "+name.decode())
    check(not records.read() and "verification/replacements.py" in table,"incomplete inventory")
    return dict(at=commit,files=len(table),
                sha256=sha(json.dumps(table,separators=(",",":"),sort_keys=True).encode()))


def compile_one(rev,binary):
    a,b,c=[read_blob(rev,name) for name in SOURCES]
    check(a.count(b"#pragma once")==b.count(b"#pragma once")==1,"unexpected header")
    check(b.count(b'#include "committee.hpp"')==c.count(b'#include "../src/replacements.hpp"')==1,
          "unexpected include")
    merged=b.replace(b'#include "committee.hpp"',a)
    code=c.replace(b'#include "../src/replacements.hpp"',merged).replace(b"#pragma once\n",b"")
    flags=["-std=c++17","-DNDEBUG","-O3","-Wall","-Wextra","-Werror","-x","c++","-"]
    compiler=os.environ.get("CXX","c++")
    run([compiler,*flags,"-o",str(binary)],input=code,check=True)
    return dict(revision=rev,files={n:sha(z) for n,z in zip(SOURCES,(a,b,c),strict=True)},
                translation=sha(code),flags=flags,binary=sha(binary.read_bytes()))


def reproduce(timing):
    check(Path.cwd()==HERE,"run from repository root")
    provenance=snapshot()
    checker=runpy.run_path("verification/replacements.py")
    data=checker["inputs"]["reconstruct"]()
    print(provenance["files"],"unchanged input files, lessons",sha(data),flush=True)
    base=Path("results/committee")
    target=json.loads((base/"replacements.json").read_bytes())
    check(sha(data)=="c8d834932d23a650c159f19d8f47f66d70b40758f02479db594d104b57b3da64",
          "wrong training data")
    builds={}
    Path("build").mkdir(exist_ok=True)
    compiler=os.environ.get("CXX","c++")
    identity=check_output([compiler,"--version"],text=True).splitlines()[0]
    for key,rev in VERSIONS.items():
        with NamedTemporaryFile(dir="build",prefix="replacement-",delete=False) as f:
            binary=Path(f.name).resolve()
        record=compile_one(rev,binary)
        check(check_output([binary,"synthetic"])==b"synthetic 56160 185516\n","synthetic totals")
        trace=run([binary,"check"],input=data,stdout=-1,check=True).stdout
        tally=checker["trace"](trace)
        check(tally==target,"different replay")
        record.update(trace=sha(trace),synthetic=[56160,185516])
        if timing:
            raw=run([binary,"speed"],input=data,stdout=-1,check=True).stdout
            record["times"]=checker["paired"](raw,tally["totals"]["purchases"])
        check(binary.is_file() and not binary.is_symlink() and sha(binary.read_bytes())==record["binary"],
              "binary changed during measurement")
        binary.unlink()
        builds[key]=record
        print(key,record["trace"],flush=True)
    return dict(input_files=provenance,lessons=sha(data),machine=platform.machine(),
                compiler=identity,builds=builds)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--time",action="store_true")
    opts=parser.parse_args()
    check(not opts.out.exists(),"choose a new output")
    result=reproduce(opts.time)
    with opts.out.open("x") as f:
        json.dump(result,f,separators=(",",":"),sort_keys=True)
        f.write("\n")
