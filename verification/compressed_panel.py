"""Independent schedule, certificates, original comparisons and resource ledger."""
from collections import Counter
from hashlib import sha256
from math import isfinite,isqrt
from pathlib import Path
import argparse
import json
import runpy

HERE=Path(__file__).parent
reader=runpy.run_path(str(HERE/"compressed.py"))
verify,check=reader["verify"],reader["check"]
old=runpy.run_path(str(HERE/"band.py"))
wide=runpy.run_path(str(HERE/"wide.py"))
SEED="7c8ee0d8259489966088a8b9f704dfc9cf45c7c1"
# Measurements preceded the parser cost repair. Only this change is
# permitted. All calculations below use the corrected reader.
FILE="verification/compressed.py"
ORIGINAL="34d54e59cba55c5a3e58a9c36bd7cd1beb40fa2f7cd56d7cfaa8c85bc0835377"
CURRENT="53eb5171c9c7abcb4efe5b0cf340d3fceb53b89ce352e804bc79e99cd5403a1d"


def read(path):
    return json.loads(path.read_bytes())


def critical():
    # Exponents are multiples of four. Use a direct exact comparison
    # against the two rational half-integer neighbors.
    for r in (24,32,40,48,56,64):
        a=200076084670672923<<(1+r//2)
        b=10**18
        t=isqrt(4*a//b)
        off=(t+1)//2
        check(b*(2*off-1)**2<=4*a<b*(2*off+1)**2,"critical offset")
        for j in (0,1,2):
            yield f"critical-{r}-{j}",(1<<r)+3+j+off


def audit(folder,clocks,out,root):
    prior=read(root/"window"/"inputs.json")["widths"]
    check(len(prior)==118,"window inventory")
    schedule={**dict(critical()),**prior}
    meta=read(folder/"inputs.json")
    historical=read(clocks/"inputs.json")
    revised={**historical,"files":{**historical["files"],FILE:CURRENT}}
    check(meta["lock"]==SEED and meta["widths"]==schedule and
          historical["files"][FILE] in (ORIGINAL,CURRENT) and
          meta in (historical,revised),"design or schedule")
    for f,code in revised["files"].items():
        check(sha256(Path(f).read_bytes()).hexdigest()==code,"changed source "+f)
    for sub in (folder,clocks):
        check({s.stem for s in sub.glob("*.json")}==set(schedule)|{"inputs"},"missing or extra files")
    outcomes={}
    totals={}
    timing={}
    wall={}
    for key,n in schedule.items():
        path=folder/(key+".json")
        case=read(path)
        check(case["width"]==n,"wrong width")
        c=read(clocks/path.name)
        check(c["sha256"]==sha256(path.read_bytes()).hexdigest(),"clock mismatch")
        needed=set()
        inventory={"width"}
        new=key.startswith("critical-")
        group="critical" if new else "old"
        summary=totals.setdefault(group,Counter())
        a=timing.setdefault(group,Counter())
        b=wall.setdefault(group,Counter())
        row=dict(width=n)
        summary["cases"]+=1
        bounds=[]
        exact=[]
        if new:
            phase=case["phase"]
            check(phase["width"]==n,"phase width")
            wide["verify"](phase)
            needed.update(("phase","phase_read"))
            inventory.add("phase")
            row["phase"]=phase["upper"]
            bounds.append(phase["upper"])
            if phase["minimum"] is not None:
                exact.append(phase["minimum"])
                summary["phase_exact"]+=1
                row["phase_exact"]=True
            # Number of integers in [(n-sqrt(9n))/2, (n+sqrt(9n))/2].
            radius=isqrt(9*n)
            count=(n+radius)//2-(n-radius+1)//2+1
            if count<100000:
                state=case["band"]
                check(state["width"]==n,"band width")
                inventory.add("band")
                needed.add("band")
                row["band"]=state["bits"]
                if state["bits"] is not None:
                    old["verify"](state)
                    needed.add("band_read")
                    exact.append(state["bits"])
                    summary["band_exact"]+=1
        else:
            prior_case=read(root/"window"/(key+".json"))
            check(prior_case["width"]==n,"overlap")
            depth=old["verify"](prior_case)["bits"]
            exact.append(depth)
            row["band"]=depth
        for p in (16,32) if new else (16,):
            label="p"+str(p)
            inventory.add(label)
            needed.update(label+"_"+suffix for suffix in ("setup","solve","read"))
            part=case[label]
            doc=part["certificate"]
            v=verify(doc)
            check(v==part["verified"] and doc["width"]==n and doc["precision"]==p,
                  "verification mismatch")
            check(part["work"]["degree"]==2*doc["terms"]-2,"degree")
            bounds.append(doc["upper"])
            summary[label+"_cases"]+=1
            summary["max_degree"]=max(summary["max_degree"],part["work"]["degree"])
            summary["max_terms"]=max(summary["max_terms"],doc["terms"])
            summary["max_coefficient_bits"]=max(summary["max_coefficient_bits"],
                                                      part["work"]["peak_coefficient_bits"])
            row[label]=[doc["upper"],doc["minimum"]]
            if doc["minimum"] is not None:
                exact.append(doc["minimum"])
                summary[label+"_exact"]+=1
                summary["solved"]+=1
                break
        check(len(set(exact))<=1 and (not exact or exact[0]<=min(bounds)),"contradictory depth")
        row["known_minimum"]=exact[0] if exact else None
        check(set(case)==inventory and set(c["timing"])==needed,"unplanned comparisons")
        for key2,(u,v) in c["timing"].items():
            check(0<=u and 0<=v and isfinite(u) and isfinite(v),"invalid cost")
            a[key2]+=u
            b[key2]+=v
        outcomes[key]=row
        if len(outcomes)%24==0:
            print(len(outcomes),"widths verified",flush=True)
    report=dict(totals=totals,results=outcomes,cpu=timing,wall=wall)
    packed=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if out.exists():
        check(out.read_bytes()==packed,"different report")
    else:
        with out.open("xb") as f:
            f.write(packed)
    print(totals,flush=True)
    print(timing,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=Path("results/compressed"))
    p.add_argument("--clocks",type=Path,default=Path("results/compressed-cost"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--root",type=Path,default=Path("results"))
    audit(**vars(p.parse_args()))
