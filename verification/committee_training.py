"""Replay every candidate price using independent action histograms and literal purchases."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import StringIO
from math import gcd
from pathlib import Path
from subprocess import run
import json
import runpy

readers=runpy.run_path(str(Path(__file__).with_name("committee_inputs.py")))
check=readers["check"]
base_names=readers["q"]["names"]
names=tuple(base_names)+("support","near_support","forced","retry_share","double_share",
                         "uncertainty","is_retry","would_double","near_uncertainty","forced_twice")
samples=(18,18,16,16,12,42,42)
modes={"support","linear","static","fresh","reversed","growing","permuted"}


def legal(law,last,mode):
    """Generate the update domain, independently of the trainer's selected axis."""
    yield [0,0,0],law
    amplitudes={2**k*s for k in range(6) for s in (-1,1)}
    if mode=="static":fields=range(1,16)
    elif mode=="support":fields=range(16,26)
    else:fields=range(1,26)
    norms=max([1]+[abs(d) for _,_,d in law])
    for axis in fields:
        inputs=[0]
        if last and mode in {"fresh","reversed","permuted","growing"}:
            inputs.append(last)
        for field in inputs:
            a,b=sorted((axis,field))
            for t in sorted(amplitudes):
                table=Counter({(u,v):8*w for u,v,w in law})
                table[a,b]+=t*norms
                common=gcd(*table.values()) or 1
                result=[[u,v,z//common] for (u,v),z in sorted(table.items()) if z]
                yield [a,b,t],result


def audit(ledger,lesson,executable,*,first=0,stop=7):
    mode=ledger["mode"]
    check(mode in modes and 0<=first<stop<=len(ledger["stages"])<=7,"audit bounds")
    check(tuple(ledger["features"])==names and ledger["unit"]==10000 and ledger["format"]==1,"feature order")
    check(ledger["sources"]==["heat","aperture","wave","fringe","pilot","pm25","dewpoint"],"sources")
    check(sha256(lesson).hexdigest()==ledger["observations"],"lesson checksum")
    # Real histories alternate the two study signals by month. Recover
    # membership from the independent stream, never from stage totals.
    headers=[line.split() for line in lesson.splitlines() if line[:1].isalpha()]
    positions=[int(row[-1]) for row in headers]
    check(Counter(positions)==Counter(dict(enumerate(samples))),"source populations")
    check(len(headers)==int(lesson.splitlines()[0]) and all(len(r)==3 for r in headers),
          "episode headers")
    result=[]
    cases=[[] for _ in positions]
    programs=[]
    last=0
    w=[]
    for t,row in enumerate(ledger["stages"][:stop]):
        if mode=="fresh":
            w=[];last=0
        start,end=(t,t) if mode=="fresh" else (6-t,6) if mode=="reversed" else (0,t)
        inds=[i for i,level in enumerate(positions) if start<=level<=end]
        check(row["episodes"]==inds,"different history")
        best=None
        trials=row["trials"]
        for j,(decl,(move,weights)) in enumerate(zip(trials,legal(w,last,mode),strict=True)):
            check(decl[:3]==move and len(decl[3])==len(inds),"different coordinate set")
            i,k,step=move
            if t>=first:
                programs.append([start,end,len(weights)]+[x for z in weights for x in z])
                for eid,charge in zip(inds,decl[3],strict=True):
                    cases[eid].append(charge)
            rank=(sum(decl[3]),bool(step),len(weights),bool(i),i,k,abs(step),step)
            if best is None or rank<best[0]:
                best=(rank,j,weights,move)
        price=best[0][0]
        check(row["queries"]==price and row["trial"]==best[1] and row["weights"]==best[2] and
              sum(trials[0][3])==row["previous"],"different coordinate choice")
        if best[3][-1]:last=best[3][1]
        w=best[2]
        if t>=first:
            result.append(dict(stage=t,queries=price,old=row["previous"],terms=w,
                               proposals=len(trials),episodes=len(inds)))
    command=[str(executable.resolve())]+(["permuted"] if mode=="permuted" else [])
    script=StringIO()
    print(len(programs),file=script)
    for x in programs:
        print(*x,file=script)
    answer=run(command,input=lesson+script.getvalue().encode(),stdout=-1,check=True)
    total=0
    digest=sha256()
    for i,(expected,text) in enumerate(zip(cases,answer.stdout.splitlines(),strict=True)):
        n,count,*charged=map(int,text.split())
        check(n==i and charged==expected,"different purchases on lesson "+str(i))
        total+=count
        digest.update((" ".join(map(str,charged))+"\n").encode())
    return dict(mode=mode,stages=result,checks=sum(map(len,cases)),
                unique=total,receipts=digest.hexdigest(),observations=ledger["observations"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for item in ("file","executable","out"):
        p.add_argument("--"+item,type=Path,required=True)
    args=p.parse_args()
    raw=args.file.read_bytes()
    replay=audit(json.loads(raw),readers["reconstruct"](),args.executable)
    replay.update(source=sha256(raw).hexdigest())
    with args.out.open("xb") as f:
        f.write((json.dumps(replay,separators=(",",":"),sort_keys=True)+"\n").encode())
    print(args.file,replay["checks"],replay["unique"],replay["receipts"])
