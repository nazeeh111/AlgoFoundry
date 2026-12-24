"""Exact witness for three mutually incompatible filter designs.

The archived experiments supply the problem and the certificate of
minimum gain. All actions and seven-place sensor inputs on the successful
paths are reconstructed from the moment equations. No optimizer or
numerical library is used. A separate replay checks the fitted policies.
"""
from fractions import Fraction as F
from itertools import combinations
from math import gcd
from pathlib import Path
import argparse
import json
import runpy

reader = runpy.run_path(str(Path(__file__).with_name("marginal_limit.py")))
signals = reader["signals"]
check, dot = signals["check"], signals["dot"]
S = 10**7
DATA = (
    ("cycle-10-06-standard","11010",6470),
    ("surface-04-05-shift","1000",155),
    ("surface-05-08-shift","1011110",1020),
)
# Each edge specifies a case and a one-based action, twice, and integer
# multipliers. A margin is the rival score minus the required score.
EDGES = (((0,2),(1,2),7,1),((1,2),(2,1),3,5),((0,2),(2,6),7,4))


# Separately fitted positive stationary laws for the three cases.
# An integer mass is normalized by the sum of the masses in its law.
SPECIALISTS = (
    ((1746,(1907,1,1,10000)),(2181,(181366,1,1,10000)),(6072,(1219401,1,1,10000))),
    ((1,(1,1,1,100)),),
    ((331,(55911,1,1,1000)),(1,(1,105027,1,1000)),
     (582,(1,308,1,1000)),(86,(1,1,747,1000))),
)


def read(file):
    return json.loads(Path(file).read_bytes())


def price(row,z):
    a,b,c,d = z
    return sum(g*d+max(0,u*a+p*b+f*c-h*d) for h,g,u,p,f in row)


def advantage(pair, law):
    # In the exact model, positive margin above 5/S selects far.
    total = norm = 0
    for mass,atom in law:
        check(type(mass) is int and mass>0 and len(atom)==4 and
              all(type(q) is int and q>0 for q in atom),"invalid policy")
        total += mass*F(price(pair[0],atom)-price(pair[1],atom),atom[-1])
        norm += mass
    check(norm>0,"missing law")
    return total/(norm*S)


def raw_case(folder,index,expected):
    name,path,loss = DATA[index]
    d = read(folder/(name+".json"))
    doc = d["reference"]["proof"]
    spec = doc["spec"]
    check(expected==dict(source=name,bits=doc["bits"],spec=spec) and d["spec"]==spec,
          "training input differs from certified case")
    check(not spec["noise"] and spec["tolerance"]=="1/100","expected unit errors")
    nodes = signals["verify"](doc)
    M,target,b,cols = signals["system"](spec)
    H = list(zip(*cols))
    m,V = reader["geometry"](doc,b,H)
    order,L = reader["pivots"](m,V)
    check(order==d["order"] and len(order)==len(path)+1,"wrong order")
    C = 1<<doc["bits"]
    budget = F(doc["real"])*C/100
    g = list(map(F,doc["dual"]))

    def readings(y):
        return [C*u+dot(r,y) for u,r in zip(b,H,strict=True)]

    def comparison(fixed):
        i = len(fixed)
        j = order[i]
        u = reader["apply"](m,V,fixed)
        a = round(u[j])
        pair = []
        B = [[dot(h,axis)/budget for axis in L[i+1:]] for h in H]
        for v in (a,a+1 if u[j]>=a else a-1):
            update = dict(fixed)
            update[j] = v
            child = reader["apply"](m,V,update)
            pair.append(reader["row_inputs"]([v/budget for v in readings(child)],
                                                g,B,child,order[i+1:]))
        return pair

    costs = {}
    choices = {}
    def enumerate_paths(prefix,fixed):
        i = len(prefix)
        j = order[i]
        u = reader["apply"](m,V,fixed)
        a = round(u[j])
        if i==len(path):
            x = readings(list(map(round,u)))
            check([dot(row,x) for row in M]==[C*v for v in target],"invalid moments")
            costs[prefix] = sum(map(abs,x))
            return
        for c,v in enumerate((a,a+1 if u[j]>=a else a-1)):
            child = fixed.copy()
            child[j] = v
            choices[prefix+str(c)] = child
            enumerate_paths(prefix+str(c),child)

    enumerate_paths("",{})
    good = {k:v for k,v in costs.items() if v<=101*budget}
    check(len(costs)==2**len(path) and good=={path:loss},"successful path set")
    pairs = [comparison(choices.get(path[:j],{})) for j in range(len(path))]
    def play(policy):
        prefix = ""
        while len(prefix)<len(path):
            i = len(prefix)
            h = len(path)-i
            name = policy["mode"]
            check(name in ("constant","remaining","elapsed"),"unknown clock")
            side = (name!="constant" and (h if name=="remaining" else i)>policy["cut"])
            pair = pairs[i] if path.startswith(prefix) else comparison(choices[prefix])
            gap = advantage(pair,policy["laws"][int(side)])
            prefix += "1" if gap>F(5,S) else "0"
        return prefix,costs[prefix]

    return dict(name=name,lower_nodes=nodes,depth=doc["bits"],order=order,path=path,
                loss=loss,alternatives=len(costs),next_loss=min(v for k,v in costs.items() if k!=path),
                limit=str(101*budget)),pairs,costs,play


def crossing(a,b,c):
    # Solve by exact elimination, independently of the determinant implementation.
    rows = a,b,c
    try:
        x = reader["solve"]([h[:3] for h in rows],[h[3] for h in rows])
    except StopIteration:
        return None
    if min(x)<0:
        return None
    d = 1
    for v in x:
        d = d//gcd(d,v.denominator)*v.denominator
    return tuple(int(v*d) for v in x)+(d,)


def conflict(terms):
    # Each term is (multiplier, rival cost, required cost). Subdivide
    # only where a term with negative coefficient changes slope.
    planes = {(1,0,0,0),(0,1,0,0),(0,0,1,0)}
    slope = [0]*3
    total = 0
    for mass,rival,desired in terms:
        check(type(mass) is int and mass>0,"multipliers")
        total += mass
        for h,g,u,p,f in desired:
            if u+p+f:
                planes.add((u,p,f,h))
        for j in range(3):
            slope[j] += mass*sum(a[j+2]-b[j+2] for a,b in zip(rival,desired,strict=True))
    check(max(slope)<=0,"positive slope at infinity")
    vertices = set()
    for x,y,z in combinations(sorted(planes),3):
        v = crossing(x,y,z)
        if v is not None:
            vertices.add(v)
    def score(v):
        return F(sum(k*(price(r,v)-price(a,v)) for k,r,a in terms),v[-1]*total*S)
    peak,where = max((score(v),v) for v in vertices)
    check(peak < -F(5,S),"tie case not excluded")
    return dict(multipliers=[q[0] for q in terms],slopes=slope,vertices=len(vertices),
                argmax=where,normalized_maximum=str(peak))


def edges(cases):
    report = []
    for a,b,p,q in EDGES:
        def term(pair,weight):
            i,j = pair
            meta,obs,_,_ = cases[i]
            required = int(meta["path"][j-1])
            return weight,obs[j-1][1-required],obs[j-1][required]
        item = conflict((term(a,p),term(b,q)))
        item["events"] = (a,b)
        report.append(item)
    return report


def assess(cases,policy):
    stats = []
    for meta,obs,costs,play in cases:
        path = meta["path"]
        check(play(policy)==(path,meta["loss"]),"wrong learned choices")
        gains = []
        for i,c in enumerate(path):
            h = len(path)-i
            side = int(h>policy["cut"])
            gain = (2*int(c)-1)*advantage(obs[i],policy["laws"][side])
            check(gain>F(5,S),"insufficient strict margin")
            gains.append(str(gain))
        stats.append(gains)
    return stats


def run(folder,sources,history,model):
    specs = read(sources)
    check(len(specs)==3,"input count")
    cases = [raw_case(folder,i,q) for i,q in enumerate(specs)]
    proofs = edges(cases)
    stages = read(history)
    check(len(stages)==3 and read(model)==stages[-1]["policy"],"export differs")
    traces = []
    for i,stage in enumerate(stages):
        meta,_,costs,play = cases[i]
        log = stage["experiment"]
        check(meta["name"]==stage["source"] and meta["path"]==log["path"] and
              list(costs.values())==log["costs"],"inconsistent teaching costs")
        check(len(stage["after"])==i+1,"stage size")
        def recorded(case,policy,result):
            path,cost = case[3](policy)
            check("".join(map(str,result["choices"]))==path and result["cost"]==cost and
                  result["success"]==(path==case[0]["path"]),"policy disagrees")
            return path
        before = recorded(cases[i],stages[i-1]["policy"],stage["before"]) if i else None
        after = [recorded(cases[j],stage["policy"],v) for j,v in enumerate(stage["after"])]
        check(after==[t[0]["path"] for t in cases[:i+1]],"unrepaired example")
        traces.append(dict(before=before,after=after))
    policy = stages[-1]["policy"]
    check(policy["mode"]=="remaining" and policy["cut"]==3 and len(policy["laws"])==2,
          "unexpected context")
    # A second small rational solution, constructed after examining the cases.
    short = dict(mode="remaining",cut=3,laws=[[(1,(1,1,5000,10000))],
                   [(10,(100000,1,1,10000)),(1,(180000,1,1,10000)),(18,(1220000,1,1,10000))]])
    individual = []
    for (meta,obs,_,play),law in zip(cases,SPECIALISTS,strict=True):
        check(play(dict(mode="constant",laws=[law]))==(meta["path"],meta["loss"]),
              "specialist failed")
        minimum = min((2*int(c)-1)*advantage(row,law)
                      for row,c in zip(obs,meta["path"],strict=True))
        check(minimum>F(5,S),"specialist requires a tie")
        individual.append(dict(law=law,minimum=str(minimum)))
    return dict(cases=[q[0] for q in cases],exclusions=proofs,stages=traces,
                margins=assess(cases,policy),short=short,short_margins=assess(cases,short),
                specialists=individual)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=Path("results/marginal-panel"))
    parser.add_argument("--sources",type=Path,default=Path("examples/remaining.json"))
    parser.add_argument("--history",type=Path,default=Path("results/remaining/stages.json"))
    parser.add_argument("--model",type=Path,default=Path("model/remaining.json"))
    parser.add_argument("--out",type=Path)
    args = vars(parser.parse_args())
    out = args.pop("out")
    report = run(**args)
    if out:
        out.parent.mkdir(exist_ok=True,parents=True)
        payload = (json.dumps(report,sort_keys=True,separators=(",",":"))+"\n").encode()
        if out.exists():
            check(out.read_bytes()==payload,"different proof at destination")
        else:
            with out.open("xb") as stream:
                stream.write(payload)
    for edge in report["exclusions"]:
        print(edge["events"],edge["vertices"],edge["normalized_maximum"],flush=True)
    print(report["stages"])
