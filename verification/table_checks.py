"""Reconstruct the paired and translated comparisons from individual cases.

Also distinguish thresholding at half total mass from inadvertently
renormalizing the retained central band. No summary table is an input.
"""
from collections import Counter
from fractions import Fraction as F
from math import comb
from pathlib import Path
import argparse
import json
import runpy

HERE=Path(__file__).parent
band=runpy.run_path(str(HERE/"band.py"))
check=band["check"]

ORDERS=("learn-0-101","learn-96-101","learn-192-101","learn-288-101","broken-101",
        "last-101","reverse-101","evolve-101","linear-101","penalty","raw-learn-288-101")
ORDER_DOC=("learn-0-101","learn-96-101","learn-192-101","learn-288-101","broken-101",
           "repeat-101","last-101","flat-101","reverse-101","evolve-101","linear-101",
           "short-2","memory","tournament","penalty","quadratic","raw-learn-288-101",
           "joint-288-101")
MIXTURE=("learn-0-101","learn-96-101","learn-192-101","learn-288-101","repeat-101",
         "last-101","evolve-101","no_next-101","no_phase-101","prior-288","order-smallest",
         "ridge-0.01","memory")
CUBE=("ordinary","every","box","savings","optimal","cube-ordinary","cube-box",
      "cube-savings","cube-optimal")
FAMILIES=("derivative","forecast","block","change","missing")


def opposite_medians():
    n=4250
    size=1<<(n-2)
    # At T=0 the objective in alpha has exactly these hinge weights.
    pairs=sorted(((F(n*(n-(n-2*i)**2),4*i*(i-1)),i,comb(n-2,i-2))
                  for i in range(2,n+1) if (n-2*i)**2<=9*n),reverse=True)
    total=sum(a for _,_,a in pairs)
    def crossing(den):
        mass=0
        for root,i,a in pairs:
            mass+=a
            if 2*mass>=den:
                return i,root,mass
        raise AssertionError("threshold never attained")
    middle,wrong,tally=crossing(total)
    pos,correct,tally2=crossing(size)
    check(middle==2103 and pos==2147 and 2*tally<size<=2*tally2 and wrong!=correct,
          "threshold example changed")
    obj=band["Check"](n)
    x,intercept,slope=obj.line(F(0))
    check(x==correct and intercept==obj.bound(x,F(0),False) and
          obj.bound(wrong,F(0),False)>intercept,"wrong descending mass crossing")
    return dict(width=n,band_crossing=middle,full_crossing=pos,
                retained_ppb=10**9*total//size,at_median_ppb=10**9*tally//size)


def paired(root,folder,group,actors,name):
    rows=sorted((root/folder).glob(group+"-*.json"))
    count=len(rows)
    is_order=name=="methods"
    check(count==(105 if is_order else 90),"panel size")
    outcome={k:Counter() for k in actors}
    for path in rows:
        r=json.loads(path.read_bytes())
        if is_order:
            depth=r["threshold"]["bits"]
            cap=F(r["limit"])*(1<<depth)
        else:
            proof=r["reference"]["proof"]
            cap=F(proof["real"])*(1<<proof["bits"])*(1+F(r["spec"]["tolerance"]))
        data=r[name]
        wins={}
        for k in actors:
            d=data[k]
            if is_order:
                w=r["spec"]["noise"] or [1]*len(d["x"])
                check(sum(abs(u)*z for u,z in zip(d["x"],w,strict=True))==d["cost"],"cost")
            wins[k]=d["cost"]<=cap
            check(wins[k]==d["success"],"incorrect success flag")
        for k in actors:
            outcome[k][wins[k],wins["learn-288-101"]]+=1
    result={}
    for k,t in outcome.items():
        result[k]=dict(hits=t[1,1]+t[1,0],both=t[1,1],neither=t[0,0],plus=t[0,1],minus=t[1,0])
    return result


def guarantees(root):
    totals={k:Counter() for k in ("minimum",)+CUBE}
    gains={k:Counter(lower=0,equal=0,higher=0) for k in ("cube-box","cube-ordinary")}
    counts=Counter()
    for f in sorted((root/"envelope").glob("*-*.json")):
        record=json.loads(f.read_bytes())
        group=record["key"].split("-")[0]
        counts[group]+=1
        totals["minimum"][group]+=record["minimum"]
        data=record["methods"]
        for label in CUBE:
            check(data[label]["bits"]>=record["minimum"],"guarantee undercuts optimum")
            totals[label][group]+=data[label]["bits"]
        for label in ("ordinary","box","savings","optimal"):
            box=data[label]
            cube=data["cube-"+label]
            check(box["lifts"]==cube["lifts"] and box["translated"]==cube["translated"]==
                  (label!="ordinary"),"plan or translation")
            check(cube["bits"]<=box["bits"],"joint check worsened the same plan")
        check(data["cube-box"]["lifts"]==data["cube-ordinary"]["lifts"],"changed direct plan")
        for label in gains:
            diff=data["cube-savings"]["bits"]-data[label]["bits"]
            gains[label]["lower" if diff<0 else "equal" if diff==0 else "higher"]+=1
    check(counts==dict(zip(FAMILIES,(20,30,30,105,105))),"envelope count")
    return dict(bits={k:[v[x] for x in FAMILIES] for k,v in totals.items()},pairs=gains)


def manuscript(text,tbl):
    def array(tag):
        part=text.split("\\tab{"+tag+"}",1)[1].split("\\midrule",1)[1].split("\\bottomrule",1)[0]
        return [[x.strip() for x in r.strip().rstrip("\\").split("&")[1:]]
                for r in part.splitlines() if "&" in r]
    for label,actors,kinds in (("orders",ORDERS,("change","missing")),
                               ("law",MIXTURE,("cycle","surface"))):
        rows=array(label)
        for k,row in zip(actors,rows,strict=True):
            d=[tbl[a][k] for a in kinds]
            scores=[str(q["hits"]) for q in d]
            net=["---" if k=="learn-288-101" else f'{q["plus"]}/{q["minus"]}' for q in d]
            check(row==scores+net,f"manuscript pair {k} {row} vs {scores+net}")
    for k,row in zip(("minimum",)+CUBE,array("feedback"),strict=True):
        check_guarantee(k,row,tbl,False)
    clean=" ".join(text.split())
    pair=tbl["envelope"]["pairs"]["cube-box"]
    phrase=f'{pair["lower"]} grids, tied on {pair["equal"]} and lost on three.'
    check(phrase in clean and pair["higher"]==3,"manuscript translated comparison")
    pair=tbl["envelope"]["pairs"]["cube-ordinary"]
    phrase=f'{pair["lower"]} wins and {pair["equal"]} ties'
    check(phrase in clean and not pair["higher"],"manuscript untranslated comparison")


def check_guarantee(k,row,tbl,show_total):
    ref=tbl["envelope"]["bits"]
    sums=ref[k]
    total=sum(sums)
    gap=total-sum(ref["minimum"])
    excess="0" if not gap else f"{gap/290:.2f}"
    expected=sums+[total] if show_total else sums
    check([int(v.replace(",","")) for v in row[:-1]]==expected and row[-1]==excess,
          "incorrect guarantee totals or excess "+k)


def public_docs(folder,tbl):
    def first_table(file):
        text=(folder/file).read_text()
        part=text[text.index("\n| "):].split("\n\n",1)[0]
        return [[v.strip() for v in r.split("|")[2:-1]] for r in part.splitlines()[3:]]
    for k,row in zip(ORDER_DOC,first_table("rounding-results.md"),strict=True):
        d=[tbl[a][k] for a in ("change","missing")]
        both=[str(x["hits"]) for x in d]
        ratios=["—" if k=="learn-288-101" else f'{x["minus"]} / {x["plus"]}' for x in d]
        check(row==both+ratios,f"incorrect public row {k} {row} vs {both+ratios}")
    for k,row in zip(("minimum",)+CUBE,first_table("precision-envelope-results.md"),strict=True):
        check_guarantee(k,row,tbl,True)


def run(root,paper,docs=None):
    data=dict(median=opposite_medians(),envelope=guarantees(root))
    for family in ("change","missing"):
        data[family]=paired(root,"round-panel",family,ORDER_DOC,"methods")
    for family in ("cycle","surface"):
        data[family]=paired(root,"marginal-panel",family,MIXTURE,"actors")
    if paper:
        manuscript(paper.read_text(),data)
    if docs:
        public_docs(docs,data)
    return data


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--paper",type=Path)
    p.add_argument("--docs",type=Path)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    data=run(args.root,args.paper,args.docs)
    print(data["median"],data["missing"]["penalty"],data["envelope"],flush=True)
    if args.out:
        result=(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
        if args.out.exists():
            check(args.out.read_bytes()==result,"different audit")
        else:
            with args.out.open("xb") as f:
                f.write(result)
