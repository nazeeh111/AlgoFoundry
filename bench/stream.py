"""Falsification using fresh fields and same-run implementation selection."""
from .run import CXX,FLAGS,read,Path,summarize,encode,subprocess,json,platform
import argparse


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    exe=Path("build/stream")
    exe.parent.mkdir(exist_ok=True)
    src=read(Path("results/locked/coast.jsonl.gz"))
    payload="".join(encode(r) for r in src)
    subprocess.run([CXX,*FLAGS,"bench/stream.cpp","-o",str(exe)],check=True)
    data=subprocess.run([str(exe)],input=payload,capture_output=True,text=True,check=True)
    file=out/"samples.csv"
    with file.open("x") as f:
        f.write(data.stdout)
    stats=summarize(file)
    ratios={}
    for region,kernels in stats.items():
        if set(kernels)!={"binary","tournament"}:
            raise ValueError("incomplete kernel comparison")
        def best_cpu(key):
            return min(q[key]["cpu_ns"] for q in kernels.values())
        ratios[region]={k:best_cpu("direct")/best_cpu(k) for k in kernels["binary"]}
        print(region,*(round(v["echo"]["cpu_speedup"],3) for v in kernels.values()),
              round(ratios[region]["echo"],3),flush=True)
    report={"data":stats,"best_ratio":ratios,"compiler":subprocess.check_output(
        [CXX,"--version"],text=True).splitlines()[0],"system":platform.system(),
        "hardware":platform.machine(),"flags":FLAGS}
    (out/"summary.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path("build/stream"))
    run(p.parse_args().out)
