"""Exhaustive starting encoders. Independently use the subdivided graphs."""
from collections import Counter
from pathlib import Path
import runpy
import sys

V=runpy.run_path(str(Path(__file__).with_name("contrast.py")))
read,check=V["read"],V["check"]
ENC,CODES=V["ENC"],V["MACHINES"]


def verify(path):
    data=read(path)
    totals=[[0]*4608 for _ in ENC]
    count=Counter()
    seen={}
    for n,form in ((1,"chain"),(2,"chain"),(3,"chain"),(4,"chain"),(4,"fork"),(5,"chain"),(5,"fork")):
        links=V["A"]["topology"](n,form)
        rows=[V["fields"](n,links,m) for m in range(1<<len(links))]
        answers={}
        for j in range(len(ENC)):
            keys=[(m.bit_count(),t[j]) for m,t in enumerate(rows)]
            groups=V["census"](rows,keys)
            if groups not in answers:
                answers[groups]=V["calculate"](rows,groups)
            size,score=answers[groups]
            count[j]+=size
            totals[j]=[a+b for a,b in zip(totals[j],score)]
            if n==2:
                for a,b in [(1,2),(15,30)]:
                    if keys[a]==keys[b]:
                        check(V["outputs"](rows[a][2])[14]!=V["outputs"](rows[b][2])[14],
                              "source 206 does not distinguish")
                        seen.setdefault(j,[a,b])
        print(n,form,len(answers),"partitions",flush=True)
    check(CODES[206]==(0,0,2,0,0,1,0,2),"bad program index")
    check(len(seen)==46 and Counter(map(tuple,seen.values()))=={(1,2):40,(15,30):6},"two-pair cover")
    best=set()
    for j,(enc,s) in enumerate(zip(ENC,totals)):
        peak=max(s)
        selected=[i for i,x in enumerate(s) if x==peak]
        active=[i for i,x in enumerate(s) if x>0]
        if all(CODES[i][1:3] in ((1,2),(3,2)) for i in selected):
            best.add(enc)
        check(data["rows"][j]==dict(encoder=list(enc),eligible=count[j],score=max(s),
              winners=selected,positive=active,witness=seen.get(j)),"starting encoder table")
    check(best=={(0,0,2),(1,5,2)} and best=={c for j,c in enumerate(ENC) if j not in seen},"converse")
    fields=read("results/second/scores.json")["by_seed"]
    records=read("results/second/charges.json")
    init=read("results/contrast/learn.json")
    for s,entry in zip(data["controls"]["initial"],init,strict=True):
        key=str(s["seed"])
        check(s["initial"]==entry["versions"][0]["code"][:3] and
              s["transferred"]==records[key]["initial"]["exact"]==(tuple(s["initial"]) in best),
              "random initial control")
        for group in ("answer","hidden","roles","runner"):
            value=fields[key]["repeat" if group=="runner" else group]["scores"]
            peak=sorted(set(value),reverse=True)[int(group=="runner")]
            check([i for i,x in enumerate(value) if x==peak]==data["controls"]["winners"],
                  "maximizer disagreement")
            check(records[key][group]==records[key]["hidden"],"charge trajectory disagreement")
    check(len(data["controls"]["winners"])==32,"size")
    print("2 of 48 teacher encoders. The same 32 maximizers and the same within-seed target histories.")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/initializations.json"))
