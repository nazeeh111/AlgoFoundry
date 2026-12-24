"""Compare three C++ indexes in fresh single-threaded processes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
from time import perf_counter

NAMES = ("history", "binary", "blocked")
KINDS = ("random", "nested", "strips")
SIZES = (128, 512, 2048, 8192)
WIDTH = (1<<31)-1
HEIGHT = (1<<30)+17


def interval(limit, rng):
    return sorted((rng.getrandbits(32)%limit, rng.getrandbits(32)%limit))


def case(index, m, seed):
    kind = KINDS[index]
    w,h = WIDTH,HEIGHT
    rng = Random(seed ^ (index<<48) ^ m)
    updates = []
    for j in range(m):
        x,z = interval(w,rng)
        y,u = interval(h,rng)
        if kind == "nested":
            x = (j+1)*w//(2*m+2)
            z = w-1-x
            y = (j+1)*h//(2*m+2)
            u = h-1-y
        if kind == "strips":
            if j%2:
                x,z = 0,w-1
            else:
                y,u = 0,h-1
        weight = (1+rng.getrandbits(8))*(-1 if rng.getrandbits(1) else 1)
        updates.append((x,z,y,u,weight))
    queries = []
    for j in range(16*m):
        x,z = interval(w,rng)
        y,u = interval(h,rng)
        if j%8 == 0:
            x,z,y,u = updates[rng.getrandbits(32)%m][:4]
        if j%8 == 1:
            z,u = x,y
        queries.append((x,z,y,u))
    return w,h,updates,queries


def digest(data):
    return sha256(data).hexdigest()


def serialize(data):
    w,h,updates,queries = data
    def line(values):
        return " ".join(map(str,values))+"\n"
    return (line([w,h,len(updates),len(queries)])+
            "".join(map(line,updates))+"".join(map(line,queries))).encode("ascii")


def single(binary, name, stream, n):
    process = subprocess.run([binary,name],input=stream,capture_output=True,check=True)
    if process.stdout.count(b"\n")!=n:
        raise ValueError("incomplete answer list")
    return process.stdout,json.loads(process.stderr)


def path_bytes(path):
    return digest(Path(path).read_bytes())


def files():
    return {s:path_bytes(s) for s in ("bench/grid_time.py","bench/grid_time.cpp",
                "bench/grid_history.hpp","kernels/grid_min.hpp")}


def run(binary, seed, out, smoke):
    mark = perf_counter()
    names = list(NAMES)
    version = subprocess.check_output([binary,"--version"],text=True).strip()
    out.mkdir(exist_ok=False,parents=True)
    meta = dict(compiler=version,platform=platform.system(),arch=platform.machine(),
                seed=seed,files=files(),smoke=smoke)
    def write(name, value):
        with (out/(name+".json")).open("x") as f:
            json.dump(value,f,sort_keys=True,separators=(",",":"))
            f.write("\n")
    write("meta",meta)
    for i,kind in enumerate(KINDS):
        for m in ((17,) if smoke else SIZES):
            data = case(i,m,seed)
            stream = serialize(data)
            expected = None
            hits = {k:[] for k in names}
            for pos in range(3):
                for k in names[pos:]+names[:pos]:
                    results, record = single(binary,k,stream,len(data[3]))
                    if expected is None:
                        expected = results
                    if results != expected:
                        raise ValueError(f"{kind}, {m}, {k} answers differ")
                    hits[k].append(record)
            def stats(z):
                return [round(1e3*median(s[t]["cpu"] for s in z),3) for t in ("build","all")]
            print(kind,m,{k:stats(v) for k,v in hits.items()},round(perf_counter()-mark,1),flush=True)
            write(f"{kind}-{m}",dict(kind=kind,updates=m,queries=len(data[3]),
                    inputs=digest(stream),answers=digest(expected),measurements=hits))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",type=Path,required=True)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--smoke",action="store_true")
    run(**vars(parser.parse_args()))
