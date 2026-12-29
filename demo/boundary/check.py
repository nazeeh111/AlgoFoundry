"""Compare the offline policy, every selectable calibration and integer execution to Python."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import subprocess
import sys
from xml.etree import ElementTree
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from algofoundry.boundary_signal import row
from algofoundry.response_search import Program, actions, after, compile_program, search

SIZES=(17,20,26,29,35,44)
SEEDS=(1,4,8,37,999998,1000000)
STAGES=("initial","counts","paths","final")


def require(condition,msg):
    if not condition:
        raise AssertionError(msg)


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.refs=set()
        self.local=set()
        self.scripts=[]

    def handle_starttag(self,tag,attrs):
        data=dict(attrs)
        if "id" in data:
            require(data["id"] not in self.ids,"duplicate id")
            self.ids.add(data["id"])
        if tag=="script":
            require("defer" in data and "src" in data,"untracked script")
            self.scripts.append(data["src"])
        for key in ("href","src"):
            if key in data:
                item=data[key]
                if item.startswith("#"):
                    self.refs.add(item[1:])
                else:
                    self.local.add(item)
        for key in ("for","aria-labelledby"):
            if key in data:
                self.refs.add(data[key])


def static_checks():
    page=Assets()
    page.feed((HERE/"index.html").read_text())
    page.close()
    require(page.scripts==["weights.js","engine.js","chart.js","twins.js","view.js"],"script order")
    require(page.refs<=page.ids,"broken local reference")
    page.local.update(re.findall(r"url\(([^)]+)\)",(HERE/"style.css").read_text()))
    for item in page.local:
        path=(HERE/item).resolve()
        require(path.is_relative_to(ROOT) and path.is_file(),item)
    graphic=ElementTree.parse(HERE/"preview.svg")
    require(graphic.getroot().attrib["viewBox"]=="0 0 1100 510","preview")
    print("Verified",len(page.ids),"unique ids and",len(page.local),"local links")


def program(value):
    return Program(value["reads"],value["p"],value["t"],value["u"],
                   tuple(tuple(x) for x in value["taps"]))


def signals(n,seed):
    state=seed*5077+333
    result=[]
    for _ in range(n+1):
        state=(state*1664525+1013904223)%(2**32)
        c=(state//4096)%3
        result.append([(1,-1,-2,2)[state//2**30] if j==c else 0 for j in range(3)])
    return result


def check(s,key,policies,cache):
    n,seed,stage,j=key
    require((s["n"],s["seed"],s["stage"],s["override"])==key,"coverage")
    if n not in cache:
        cache[n]=[row(t) for t in range(n+1)]
    R=cache[n]
    if (n,stage) not in cache:
        result,log=search(R[n],R.__getitem__,policies[stage],1)
        cache[n,stage]=result,log[0][0]
    result,recommend=cache[n,stage]
    opened=recommend if j is None else j
    require((s["opened"],s["suggestion"])==(opened,recommend),"choice")
    if (n,"base") not in cache:
        cache[n,"base"]=actions(R[n])
    base,options=cache[n,"base"]
    require(program(s["first"])==base,"wrong baseline")
    if j is not None:
        result=base
        for a in options:
            if a.time==j:
                cost,u=after(a,R[j])
                if cost<result.reads:
                    result=compile_program(R[n],a.p,j,u,R[j])
    actual=program(s["program"])
    require(result==actual,"calibration or synthesis")
    actual.check(R[n],R[opened] if actual.time!=-1 else None)
    z=[[int(x) for x in v] for v in s["initial"]]
    edge=[[sum(r[i]*z[i][c] for i in range(len(r))) for c in range(3)] for r in R]
    require(edge==signals(n,seed)==[[int(x) for x in v] for v in s["edge"]],"direct evolution")
    total=[sum(z[i][c]*u for i,u in actual.taps) for c in range(3)]
    rem=[v%actual.period for v in total]
    require(total==list(map(int,s["sum"])) and s["residues"]==rem,"integer sum")
    require(s["scores"]==[min(x,actual.period-x) for x in rem],"scores")
    require(actual.select(z.__getitem__)==s["winner"] and edge[-1][s["winner"]]!=0,"decision")


def twin_checks():
    """Compare all altered programs and every slider value with the exact optimizer."""
    from fractions import Fraction as F
    from algofoundry.response_projection import project
    from algofoundry.response_regret import bounds
    from verification.response_projection import verify,witness
    script="""
    for(const f of ['weights','engine','twins'])require('./'+f+'.js');
    const systems=BoundaryTwins.comparison();
    const curves=Array.from({length:19},(_,i)=>BoundaryTwins.mix(18+i,systems));
    console.log(JSON.stringify({systems,curves}));
    """
    demo=json.loads(subprocess.check_output(["node","-e",script],cwd=HERE))
    base=[list(row(t)) for t in range(21)]
    first,options=actions(base[-1])
    cheaper=base.copy()
    cheaper[19]=[(-10*x)%17 for x in base[-1][:-1]]
    trap=cheaper.copy()
    trap[7]=[1]+[0]*6+[1]
    prices=[]
    for instrument,rows in zip(demo["systems"],[base,cheaper,trap],strict=True):
        expected=[]
        for j,raw in enumerate(instrument["answers"]):
            result=first
            for a in options:
                if a.time==j:
                    cost,u=after(a,rows[j])
                    if cost<result.reads:
                        result=compile_program(rows[-1],a.p,j,u,rows[j])
            require(program(raw)==result,"altered coefficients")
            expected.append(result.reads)
        require(len(expected)==20 and min(expected)==instrument["best"],"instrument minimum")
        prices.append(expected)
    require([j for j,v in enumerate(prices[0]) if v<4]==[7],"other profitable time")
    f,I=bounds(base[-1])
    p={t:F(int(t==7)) for t in I}
    for k,curve in zip(range(18,37),demo["curves"],strict=True):
        limit=F(k,12)
        q=project(f,I,p,limit)
        verify(f,I,p,limit,q,witness(f,I,p,limit,q))
        require(curve["times"]==[7,18,19] and
                [q[t]*72 for t in curve["times"]]==curve["law"] and
                sum(curve["law"])==72 and curve["gap"]==72*limit,"curve")
        require([sum(q[j]*c[j] for j in I)*72 for c in prices]==curve["bills"],"expectation")
    print("Verified 60 programs on three instruments and all 19 slider positions")


def main():
    static_checks()
    twin_checks()
    for file in ("preview.cjs","controls.cjs"):
        subprocess.run(["node",str(HERE/file)],check=True)
    source=(ROOT/"model/response.json").read_bytes()
    policies=json.loads(zlib.decompress((ROOT/"results/response/training.zlib").read_bytes()))["policies"]
    require(policies["final"]==json.loads(source),"weight drift")
    raw=subprocess.check_output(["node",str(HERE/"compare.cjs")])
    keys=[]
    for n in SIZES:
        keys.extend((n,i,k,None) for i in SEEDS for k in STAGES)
        keys.extend((n,4,"final",j) for j in range(n))
    cache={}
    for line,key in zip(raw.splitlines(),keys,strict=True):
        check(json.loads(line),key,policies,cache)
    print("Verified",len(keys),"cross-language cases including",sum(SIZES),"manual calibrations")
    print("Model SHA-256",sha256(source).hexdigest())


if __name__=="__main__":
    main()
