"""Independent numerical cross-checks for the four tables in transition.tex."""
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import runpy
from statistics import median
import sys

E=runpy.run_path(str(Path(__file__).with_name("edits.py")))
check=E["check"]
good={25,58}


def read(name):
    return json.loads(Path("results",name+".json").read_bytes())


def tables(src):
    out={}
    for name in ("transfer","contrast","survivors","time"):
        body=src.split(r"\tab{"+name+"}")[1].split(r"\midrule",1)[1].split(r"\bottomrule")[0]
        rows=[]
        for line in body.splitlines():
            if " & " in line:
                check(line.endswith("\\\\"),"malformed table row")
                rows.append(tuple(x.strip() for x in line[:-2].split("&")))
        out[name]=rows
    return out


def transfer(rows):
    report=read("edits/report")
    decisions=read("edits/decisions")
    expected=[]
    def setting(label,kind,*methods):
        counts=[]
        for method in methods:
            cases=report["pools"][kind][method]
            totals=0
            forced=[]
            for case in cases:
                trial=decisions[kind][case["prior"]]
                first=trial["path"][0]
                totals+=int(len(case["exact"])>1 and case["exact"][1])
                keep=set(first["survivors"])
                forced.append(bool(keep) and keep<=good)
            check(len(cases)==5 and len(set(forced))==1,label)
            counts.append((label,f"{totals}/5","Yes" if forced[0] else "No"))
        check(len(set(counts))==1,"pooled treatments differ")
        expected.append(counts[0])
    setting("Initial source weights","given","5-joint-0","5-reverse-0")
    setting("After one earlier answer","given","5-joint-1","5-reverse-1")
    setting("After both answers, either order","given","5-joint-2","5-reverse-2")
    setting("Reversed meaning of both answers","given","5-flip-2")
    setting("Earlier selector with wrong final XOR","given","parity")
    setting("Transfer with incorrect path count","incorrect","released")
    setting("Fresh, same endpoint path","given","scratch")
    setting("Fresh, chooses any rooting of a path","paths","scratch")
    setting("Fresh, chooses any tree","branch","scratch")
    check(rows==expected,"transfer table differs "+str(expected))


def contrast(rows):
    obj=read("second/scores")["by_seed"]
    runs=read("second/charges")
    first=read("contrast/dispersion")
    expect=[("First objective",f'{first["pairs"]:,}',f'{max(first["scores"]):,}',
             str(sum(x["exact"] for x in read("contrast/test")["fits"]))+"/5")]
    for label,name in [("Repeat unchanged","repeat"),("Same first answer","answer"),
                       ("Same hidden histogram","hidden"),("Continue first weights","continue"),
                       ("Match link roles explicitly","roles"),("Runner-up","runner")]:
        scores=set()
        for seed in obj:
            key={"continue":"hidden","runner":"repeat"}.get(name,name)
            entry=obj[seed][key]
            v=sorted(set(entry["scores"]),reverse=True)[int(name=="runner")]
            scores.add((entry["pairs"],v))
        check(len(scores)==1 and len(obj)==len(runs)==5,"unequal conditions")
        a,b=scores.pop()
        num=sum(x[name]["exact"] for x in runs.values())
        expect.append((label,f"{a:,}",f"{b:,}",f"{num}/5"))
    check(rows==expect,"comparison table differs "+str(expect))


def trees(rows):
    # Independent enumeration by adding one last leaf, with minimum covers.
    shapes=E["all_trees"]()
    keep={k:{i for i,v in enumerate(values) if v==best} for k,(best,_,values) in shapes.items()}
    check(set.intersection(*keep.values())==good,"finite candidate intersection")
    stats=[]
    for n in range(1,8):
        sizes=[len(v) for k,v in keep.items() if len(k)==2*n]
        stats.append((len(sizes),min(sizes)))
    check(stats==[(1,48),(1,12),(2,4),(4,6),(9,3),(20,3),(48,2)],"one-tree teaching")
    check(keep["((()())(()()))"]==good,"seven-site witness")
    check(keep["(()())"] & keep["((())(()))"]==good,"two centered paths")
    check(all(a>=good for a in keep.values()),"false refutation")
    first=keep["((()))"]
    check(first==set.intersection(*(a for k,a in keep.items() if k.count("()")==1)),
          "endpoint paths")
    acc=read("edit-test/accuracy")
    names=["Constant zero","AND","XOR","OR","Complemented XOR","Constant one"]
    expected=[]
    for i in sorted(first):
        f,g,x,y=E["CODES"][i]
        r=acc["methods"]["all"][i]
        check(g==2 and r["total"]==2970,"calibrated program")
        expected.append((names[f],f"{x}{y}",f'{r["exact"]:,}',f'{r["worst"]:,}'))
    check(expected==rows,"survivor table differs "+str(expected))
    print("Rooted shapes and minimum survivor counts",stats)


def timing(rows,src):
    data=read("binary-time/times")["summary"]
    groups=defaultdict(dict)
    with Path("results/binary-time/binary.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            if row["stage"]=="answers":
                check(row["method"]=="leaf","uncategorized answer")
                continue
            check(row["stage"] in ("build","query"),"timing stage")
            key=(row["tag"],row["k"],row["method"])
            block=int(row["repeats"])*int(row["cases"])
            check(block>0 and row["round"] not in groups[key],"duplicate or empty round")
            groups[key][row["round"]]=int(row["cpu_ns"])/block
    fields=("specialized","generic","ordered","incremental","unary")
    cases=("path","binary","cayley","recursive","series","mixed")
    labels=("Path","Binary",r'Pr\"ufer',"Recursive","Series","Mixed")
    wins=Counter()
    ratios=[]
    faster=0
    expected=[]
    for family,label in zip(cases,labels,strict=True):
        for k in ("2","8","32","128"):
            record=data[family]["query"][k]
            times=[]
            for name in fields:
                g=groups.pop((family,k,name))
                t=median(g.values())
                check(len(g)==11 and t==record[name]["cpu"],"wrong raw timing median")
                times.append(t)
            leaders=tuple(f for f,t in zip(fields,times) if t==min(times))
            wins[leaders]+=1
            if len(leaders)>1:
                check((family,k,min(times))==("cayley","2",78.125),"unexpected tie")
            ratios.append(times[0]/times[1])
            faster+=times[2]<times[1]
            if k=="8":
                expected.append((label,*(f"{v/1000:.3f}" for v in times)))
    check(len(groups)==24,"timing groups")
    for (family,k,method),values in groups.items():
        check(k=="0" and len(values)==9 and median(values.values())==data[family]["build"][method]["cpu"],
              "build median")
    check(wins=={("incremental",):13,("unary",):2,("incremental","unary"):1,
                 ("generic",):3,("ordered",):5},"win counts "+str(wins))
    check(min(ratios)>1 and round(median(ratios),2)==1.78 and faster==16,"ratios")
    check("won 13 cells outright" in src and r"tied at 78.125\,ns" in src,"timing prose")
    check(expected==rows,"time table differs "+str(expected))


def verify(path):
    src=path.read_text()
    rows=tables(src)
    transfer(rows["transfer"])
    contrast(rows["contrast"])
    trees(rows["survivors"])
    timing(rows["time"],src)
    mesh=read("edit-bench/mesh-edits")
    check(mesh["totals"]==dict(both=530148,graphs=568,single=16202) and
          mesh["histogram"]["001"]==14959 and mesh["histogram"]["111"]==13367,"joint effects")
    check((read("binary")["answers_per_interface"],read("binary")["incorrect_preserved"])==
          (285120,255100),"faithful errors")
    for rec,field,precision in [("mini","cpu",3),("contrast","total_cpu",2),("second","total_cpu",2),
                               ("contrast","fit_cpu",2),("second","train_cpu",2),
                               ("edits","total_cpu",2),("edit-eval","cpu",2)]:
        check(f'{read(rec+"-cost")[field]:.{precision}f}' in src,rec+" time")
    print("All four tables, timing tie, joint effects and reported fit costs verified")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path("paper/transition/transition.tex"))
