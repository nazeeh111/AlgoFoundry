from pathlib import Path
import json
from .learn import initialize, save, load, fit, score, development, phase
from .matrix import native


def main():
    d=Path("build/cheap")
    d.mkdir(exist_ok=True)
    ts=development()
    results={}
    def probe(name,policy="local",**kw):
        results[name]=score(ts,policy,**kw)
        print(name,results[name],flush=True)
    probe("scarce","scarce")
    params=initialize(135)
    save(params,d/"before.af")
    old=d/"before.af"
    probe("initial",weights=old)
    seen=[]
    for i,count in enumerate([320,720,680]):
        train=phase(i,count,112+i)
        response=native(train,"local",weights=old,seed=32+i,labels=True,teacher="greedy" if i<2 else "local")
        rows=[json.loads(x) for x in response.stdout.splitlines()]
        (d/f"{i}.jsonl").write_text(response.stdout)
        (d/f"{i}.log").write_text(response.stderr)
        print("decisions",len(rows),flush=True)
        seen+=rows
        stats=fit(params,seen,903+i,epochs=22,rate=.013/(1+i*.5))
        old=d/f"stage{i}.af"
        save(params,old)
        params=load(old)
        probe(f"stage{i}",weights=old)
        print(stats,flush=True)
    for temp in [.4,.9,1.6]:
        for k in [4,8]:
            probe(f"sample-{temp}-{k}",weights=old,attempts=k,temp=temp)
    for temp in [.1,.25,.5]:
        probe(f"greedy-{temp}","greedy",attempts=8,temp=temp)
    for width in [4,8,16,32]:
        probe(f"width-{width}",weights=old,width=width)
    (d/"report.json").write_text(json.dumps(results,indent=2))


if __name__ == '__main__':
    main()
