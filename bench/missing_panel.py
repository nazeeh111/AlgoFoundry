"""Frozen widths for the one-gap law. No measurements are used in model selection."""
from pathlib import Path
from hashlib import sha256
from time import process_time,perf_counter
import argparse
import statistics

from algofoundry.missing import Profile
from algofoundry.scan import check
from algofoundry.scan_search import read,save


def widths():
    # 2048 consecutive widths, then continue two prescribed sequences.
    return sorted(set(range(4,2052))|{8196}|{j*(1<<r)+4 for j in (1,3) for r in range(13)})


def benchmark_cases():
    return [4+(1<<r) for r in range(4,14)]


class Sorting(Profile):
    """Hold fixed the algebraic reduction and outer search. Sort every row."""
    def median(self,v,C):
        roots=sorted(range(2,self.N+1),key=lambda i:(self.level(v,C,i),-i))
        self.queries+=len(roots)
        cum=0
        for i in roots:
            cum+=self.prefix[i-1]-self.prefix[i-2]
            if 2*cum>=self.total:
                return i
        raise ValueError("no median")


def test(n,algorithm):
    cpu,wall=process_time(),perf_counter()
    p=algorithm(n)
    result,work=p.solve()
    timing=dict(cpu=process_time()-cpu,elapsed=perf_counter()-wall)
    # Count the actual bit length of the mathematical prefix integers.
    work["table_bits"]=sum(x.bit_length() for x in p.prefix)
    return result,work,timing


def measure(seed,records,out):
    for n in benchmark_cases():
        existing=out/f"width-{n}.json"
        if existing.exists():
            prior=read(existing)
            check(prior["seed"]==seed and prior["width"]==n and
                  len(prior["times"])==(6 if n<=1028 else 3),"stale timing")
            continue
        rows=[]
        for j in range(3):
            actors={"rank":Profile}
            if n<=1028:
                actors["sort"]=Sorting
            for label in sorted(actors,key=lambda a:sha256(f"{seed}/{n}/{j}/{a}".encode()).digest()):
                found,work,price=test(n,actors[label])
                check(found==records[str(n)]["certificate"],"timed result drift")
                rows.append(dict(method=label,repeat=j,work=work,**price))
        save(out/f"width-{n}.json",dict(seed=seed,width=n,times=rows))
        print("timed",n,[(key,round(1000*statistics.median(
            r["cpu"] for r in rows if r["method"]==key),4)) for key in actors],flush=True)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def run(seed,out,cost,resume,fixture,no_timing):
    check(len(seed)==40 and all(z in "0123456789abcdef" for z in seed),"revision")
    paths=("algofoundry/missing.py","docs/missing-law.md","docs/missing-algorithm.md",
           "verification/missing_constants.py","verification/missing.py","bench/missing_panel.py")
    chosen=[4,5,6] if fixture else widths()
    manifest=dict(seed=seed,files={p:digest(p) for p in paths},widths=chosen,
                  timed=[] if fixture else benchmark_cases())
    if resume:
        for p in (out,cost):
            check(read(p/"inputs.json")==manifest,"stale width comparison")
    for folder in (out,cost):
        folder.mkdir(parents=True,exist_ok=resume)
        save(folder/"inputs.json",manifest)
    all_records={}
    for start in range(0,len(chosen),32):
        group=chosen[start:start+32]
        file=f"range-{group[0]:05}.json"
        if resume and (out/file).exists() and (cost/file).exists():
            found=read(out/file)
            check(set(found)==set(map(str,group))==set(read(cost/file)),"incomplete block")
            all_records.update(found)
            continue
        results={}
        logs={}
        for n in group:
            record,work,price=test(n,Profile)
            results[str(n)]=dict(certificate=record,work=work)
            logs[str(n)]=price
        save(out/file,results)
        if not (cost/file).exists():
            save(cost/file,logs)
        all_records.update(results)
        print(group[0],group[-1],round(sum(u["cpu"] for u in logs.values()),6),flush=True)
    if not fixture and not no_timing:
        check(all(n in chosen for n in benchmark_cases()),"timed width missing")
        measure(seed,all_records,cost)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cost",type=Path,required=True)
    p.add_argument("--resume",action="store_true")
    p.add_argument("--fixture",action="store_true")
    p.add_argument("--no-timing",action="store_true")
    run(**vars(p.parse_args()))
