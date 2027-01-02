"""Rebuild all weights and development histories without opening a target table."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import mkstemp
from time import monotonic, process_time
import os
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.gatecodec import ensure
from bench.gate_controls import ANSWERS, CONTROL, EXPOSED, answers, prior, recent
from bench.gate_fit import MODEL, JOURNAL, train, encoded
from bench.gate_risk import RANK, FIT, learn


@contextmanager
def engines():
    """Keep only the portable sources. Remove exactly the binaries this call made."""
    built = {}
    cxx = os.environ.get("CXX", "c++")
    try:
        for name in ("scan", "boost"):
            handle, dest = mkstemp(prefix="gate-"+name+"-", dir=".")
            os.close(handle)
            target = Path(dest).resolve()
            ensure(target.is_file() and target.stat().st_size == 0, "unexpected build target")
            built[target] = sha256(b"").digest()
            run([cxx, "-std=c++17", "-O3", "-Wall", "-Wextra", "-pedantic",
                 f"bench/gate_{name}.cpp", "-o", str(target)], check=True)
            ensure(target.is_file() and target.resolve() == target and
                   os.access(target, os.X_OK), "missing executable")
            built[target] = sha256(target.read_bytes()).digest()
        yield tuple(map(str, built))
    finally:
        for file, digest in built.items():
            ensure(file.resolve() == file and file.stat().st_nlink == 1 and
                   sha256(file.read_bytes()).digest() == digest, "build artifact changed")
            file.unlink()


def replay():
    start, cpu = monotonic(), process_time()
    with engines() as (solver, booster):
        programs, evidence, y, _, ends = train(solver, True)
        ensure(encoded(programs) == MODEL.read_bytes() and
               encoded(evidence) == JOURNAL.read_bytes(), "program discovery changed")
        ensure(prior(y) == zlib.decompress(EXPOSED.read_bytes()), "prior exposure changed")
        ensure(encoded(answers(solver, y)) == ANSWERS.read_bytes(), "training answer sets")
        control = recent(solver, y, ends)
        ensure(encoded(control) == CONTROL.read_bytes(), "recent control changed")
        risk, rounds = learn(solver, booster, y, ends, programs, True)
        ensure(encoded(risk) == RANK.read_bytes() and
               encoded(rounds) == FIT.read_bytes(), "learner changed")
        total = evidence["basic_calls"]+sum(r["calls"] for r in evidence["stages"])
        print("Full training fits. Dictionary, ranking and recent control",
              total, sum(r["calls"] for r in rounds), control["calls"])
    for file in (MODEL, RANK, CONTROL):
        print(file, sha256(file.read_bytes()).hexdigest())
    print("Development elapsed and parent process seconds", round(monotonic()-start, 3),
          round(process_time()-cpu, 3))


if __name__ == "__main__":
    replay()
