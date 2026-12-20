"""Compile certified filters as C11 and compare int16 outputs with exact integers."""
from pathlib import Path
from hashlib import sha256
from time import process_time,perf_counter
import argparse
import json
import os
import random
import subprocess
import resource
import struct
from algofoundry.design import header,weights,dynamic_range
from algofoundry.scan import check
from algofoundry.scan_search import read,save
from verification.noise import certificate


def samples(cert,count):
    k=cert["k"]
    row=weights(cert)
    n=len(row)
    yield [0]*n
    for extreme in (-32768,32767):
        yield [extreme]*n
        for j in range(n):
            sample=[0]*n
            sample[j]=extreme
            yield sample
    hi=[32767 if t>0 else -32768 for t in row]
    lo=[-x-1 for x in hi]
    yield hi
    yield lo
    # Integer-valued polynomial, evaluated only over the bounded fixture grid.
    yield [100-5*i+i**2 for i in range(n)]
    rng=random.Random(f"independent-c/{k}/{n}/{cert['bits']}/{cert['future']}")
    for _ in range(count):
        yield [rng.randrange(-32768,32768) for _ in range(n)]


def code(i,cert):
    body=header(cert)
    for key in ("ALGOFOUNDRY_FILTER_H","AF_SAMPLES","AF_FRACTION_BITS","AF_DENOMINATOR",
                "af_numerator"):
        body=body.replace(key,f"{key}_{i}")
    return body


def run(folder,build,report,cost,extra=(),count=1024):
    before=process_time(),perf_counter(),resource.getrusage(resource.RUSAGE_CHILDREN)
    files=sorted(folder.glob("*.json"))+list(extra)
    check(files and len({f.stem for f in files})==len(files),"sources")
    build.mkdir(exist_ok=True,parents=True)
    gen=build/"checked_filters.c"
    exe=build/"checked_filters"
    fixed=["#include <stdint.h>\n#include <stdio.h>"]
    body=["int main(void) {"]
    packed=bytearray()
    reference=[]
    receipts={}
    for i,path in enumerate(files):
        cert=read(path)
        certificate(cert)
        w=weights(cert)
        limits=dynamic_range(w)
        check(limits["signed_bits"]<=64,"requires wider arithmetic")
        fixed.append(code(i,cert))
        begin=len(reference)
        for row in samples(cert,count):
            packed.extend(struct.pack("="+"h"*len(row),*row))
            reference.append(sum(x*y for x,y in zip(row,w)))
        n=len(reference)-begin
        check(min(reference[begin:])==limits["lowest"] and max(reference[begin:])==limits["highest"],
              "missing extremum")
        body.extend([f"    for (unsigned j=0; j<{n}; ++j) {{",
                     f"        int16_t sample[{len(w)}];",
                     f"        if (fread(sample,sizeof(int16_t),{len(w)},stdin)!={len(w)}) return 2;",
                     f"        int64_t value=af_numerator_{i}(sample);",
                     "        if (fwrite(&value,sizeof(value),1,stdout)!=1) return 3;",
                     "    }"])
        receipts[path.stem]=dict(width=limits["signed_bits"],cases=n,
                                 header=sha256(header(cert).encode()).hexdigest())
    body.extend(["    return fgetc(stdin)==EOF ? 0 : 4;","}"])
    gen.write_text("\n".join(fixed+body)+"\n")
    subprocess.run([os.environ.get("CC","cc"),"-O3","-std=c11","-Wall","-Wextra","-Werror",
                    "-pedantic",str(gen),"-o",str(exe)],check=True)
    out=subprocess.run([str(exe.resolve())],input=packed,check=True,capture_output=True)
    got=[v[0] for v in struct.iter_unpack("=q",out.stdout)]
    check(got==reference,"compiled outputs differ")
    result=dict(signed16=receipts,checked=len(reference),
                digest=sha256(json.dumps(got,separators=(",",":")).encode()).hexdigest())
    if report:
        save(report,result)
    if cost:
        end=resource.getrusage(resource.RUSAGE_CHILDREN)
        save(cost,dict(cpu=process_time()-before[0],elapsed=perf_counter()-before[1],
                       child_cpu=end.ru_utime+end.ru_stime-before[2].ru_utime-before[2].ru_stime))
    print("verified",len(reference),"exact C outputs for",len(files),"filters, signed bits",
          min(r["width"] for r in receipts.values()),max(r["width"] for r in receipts.values()))
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=Path("results/short-proofs"))
    parser.add_argument("--build",type=Path,default=Path("build/filter-c"))
    parser.add_argument("--report",type=Path)
    parser.add_argument("--cost",type=Path)
    parser.add_argument("--extra",type=Path,nargs="*",default=[])
    run(**vars(parser.parse_args()))
