"""Exercise compressed dyadic certificates at widths up to 1025 bits long."""
from hashlib import shake_256,sha256
from pathlib import Path
from time import process_time,perf_counter
import argparse

from algofoundry.wide import design
from algofoundry.wide_finite import sequence,find
from algofoundry.scan import check
from algofoundry.scan_search import read,save


BANDS=(16,20,24,32,40,64,96,128,192,256,512,1024)
SEED="d7a63e2e9641610fda544484c55970792035a026"
FILES=("docs/wide-plan.md","algofoundry/wide.py","algofoundry/wide_finite.py","bench/wide.py",
       "verification/wide.py","verification/wide_finite.py")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def width(r,i):
    key=f"{SEED}/wide/{r}/{i}".encode("ascii")
    offset=int.from_bytes(shake_256(key).digest((r+7)//8),"big")%(1<<(r-8))
    return 4+(1<<r)+(i<<(r-8))+offset


def run(out,cost=None,resume=False):
    manifest=dict(seed=SEED,sources={p:digest(p) for p in FILES},bands=list(BANDS),blocks=256)
    for folder in (out,cost):
        if folder:
            folder.mkdir(exist_ok=resume,parents=True)
            save(folder/"inputs.json",manifest)

    def generate(stem,create):
        target=out/(stem+".json")
        if resume and target.exists() and (not cost or (cost/target.name).exists()):
            if cost:
                check(read(cost/target.name)["digest"]==digest(target),"clock identity")
            return read(target)
        start=process_time(),perf_counter()
        result=create()
        measure=dict(cpu=process_time()-start[0],wall=perf_counter()-start[1])
        save(target,result)
        if cost:
            save(cost/target.name,dict(measure,digest=digest(target)))
        return result

    for r in range(12,16):
        data=generate(f"finite-{r}",lambda:sequence(r))
        print("finite",data["width"],data["bits"],flush=True)
    for r in BANDS:
        def band():
            methods=[]
            proof=None
            for i in range(256):
                d=design(width(r,i))
                check(d["route"]=="normal","unexpected route")
                p=d.pop("proof")
                if proof is None:
                    proof=p
                check(proof==p,"different constants within band")
                methods.append(d)
            return dict(exponent=r,proof=proof,rows=methods)
        result=generate(f"band-{r}",band)
        valid=[x for x in result["rows"] if x["minimum"] is not None]
        print(r,len(valid),"of 256 exact",flush=True)
        if r==16:
            # Additional check against the original signed coefficients
            # at the first four exact, non-progression answers.
            for i,t in enumerate(valid[:4]):
                def finite():
                    d=find(t["width"],t["minimum"])
                    d["integer"]=t["integer"]
                    return d
                generate(f"overlap-{i}",finite)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path)
    p.add_argument("--resume",action="store_true")
    run(**vars(p.parse_args()))
