"""Standard-library reimplementation of latent rule inference and checking.

The files needed here are also included as standalone paper artifacts.
No imports from the selector, training loop, task generator or optimizer.
"""
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import exp, log, prod, sqrt, isclose
from pathlib import Path
import json
import runpy
import sys

pair = runpy.run_path(str(Path(__file__).with_name("pair.py")))
check = pair["check"]
OPERATIONS = [(0,0,0),(0,0,1),(0,1,0),(0,1,1),(1,0,1),(1,1,1)]
N = (2,6,4,2,2,2,2)
ALL = list(product(*(range(k) for k in N)))


def independent(g):
    @lru_cache(None)
    def size(rest):
        if not rest:
            return 0
        component = {min(rest)}
        todo = list(component)
        while todo:
            u = todo.pop()
            for v in (g[u]&rest)-component:
                component.add(v)
                todo.append(v)
        if len(component)!=len(rest):
            return size(frozenset(component))+size(rest-component)
        pivot = max(rest,key=lambda i:len(g[i]&rest))
        other = rest-{pivot}
        return max(size(other),1+size(other-g[pivot]))
    full = frozenset(range(len(g)))
    alpha = size(full)
    values = [1+size(full-set(row)-{i}) for i,row in enumerate(g)]
    size.cache_clear()
    return alpha,values


def links(g):
    """Recover every maximal link between junctions, including self-returns."""
    hubs = {i for i,row in enumerate(g) if len(row)==3}
    check(hubs and all(len(a) in [2,3] for a in g), "bad junctions")
    covered = set()
    raw = []
    rings = {}
    for v in sorted(hubs):
        for i in sorted(g[v]):
            if tuple(sorted([v,i])) in covered:
                continue
            path = [v,i]
            while path[-1] not in hubs:
                path.append(next(iter(g[path[-1]]-{path[-2]})))
                check(len(path)<=len(g)+1, "endless walk")
            for a,b in zip(path,path[1:]):
                edge = tuple(sorted([a,b]))
                check(edge not in covered,"repeated link")
                covered.add(edge)
            if path[-1]==v:
                check(v not in rings and len(path)%2==0, "bad terminal")
                rings[v] = set(path[1:-1])
            else:
                raw.append((v,path[-1],len(path)-1))
    check(len(covered)*2 == sum(map(len,g)), "uncovered edge")
    check(len(raw)==len(hubs)-1, "bad skeleton")
    return raw,rings


def run(g, proposals, code, rings):
    """Evaluate recursively by an independent gate implementation."""
    a,op,f,*out = code
    hidden = {v for c in rings.values() for v in c}
    body = {u:set(v)-hidden for u,v in enumerate(g) if u not in hidden}
    @lru_cache(None)
    def send(src, parent):
        if src in rings:
            return a
        values = [send(k,src) for k in body[src]-{parent}]
        if not values:
            s = int(op in (1,4))
        elif len(values)==1:
            s = values[0]
        elif op in (0,5):
            s = int(op==5)
        elif op in (1,3):
            s = int(all(values) if op==1 else any(values))
        else:
            s = (sum(values)+(len(values)-1)*int(op==4))%2
        return f%2 if s else f//2
    check(all(len(g[v])==2 for v in proposals), "not a pair")
    result = [out[3] if v in hidden else out[sum(send(u,v) for u in body[v])] for v in proposals]
    send.cache_clear()
    return result


def softmax(row):
    u = [exp(w-max(row)) for w in row]
    return [x/sum(u) for x in u]


def loss_gradient(weights, allowed):
    """Differentiate the product of probabilities of independent choices."""
    p = [softmax(row) for row in weights]
    mass = [prod(p[j][v] for j,v in enumerate(code)) for code in allowed]
    z = sum(mass)
    grad = [row.copy() for row in p]
    for code,x in zip(allowed,mass):
        for j,v in enumerate(code):
            grad[j][v] -= x/z
    return -log(z),grad


def close(x,y):
    check(isclose(x,y,rel_tol=1e-7,abs_tol=1e-8), "training does not replicate")


def replay(training, target, design, panel, widths=N):
    universe = list(product(*(range(n) for n in widths)))
    def decode(item):
        x = item["logits"]
        check(tuple(map(len,x))==widths,"wrong width")
        code = [u.index(max(u)) for u in x]
        check(code==item["code"], "decoded weights")
        return code
    steps = 0
    checkpoints = training["versions"]
    check(len(checkpoints) in (len(design),len(design)+1) and len(training["history"])==len(design),"training stages")
    for j,item in enumerate(checkpoints):
        check(item["steps"]==96*j,"step count")
        decode(item)
    w = [row.copy() for row in checkpoints[0]["logits"]]
    m = [[0.]*n for n in widths]
    v = [[0.]*n for n in widths]
    live = set(range(len(universe)))
    for j, (entry,k) in enumerate(zip(training["history"], design), start=1):
        check(entry["j"]==k and entry["answer"]==target[k],"wrong class or order")
        live = {u for u in live if panel[k][u]==target[k]}
        allowed = [universe[i] for i in sorted(live)]
        if not live:
            check(len(checkpoints)==j and len(design)==j and entry["remaining"]==0,"inconsistent stop")
            return
        check(len(live)==entry["remaining"] and len(entry["loss"])==96, "wrong size")
        for cost in entry["loss"]:
            steps += 1
            objective,gradient = loss_gradient(w,allowed)
            close(objective,cost)
            for r,row in enumerate(gradient):
                for i,g in enumerate(row):
                    m[r][i] += .1*(g-m[r][i])
                    v[r][i] += .001*(g*g-v[r][i])
                    mh = m[r][i]/(1-.9**steps)
                    vh = v[r][i]/(1-.999**steps)
                    w[r][i] -= .12*mh/(sqrt(vh)+1.e-8)
        check(j<len(checkpoints),"no checkpoint")
        close(loss_gradient(w,allowed)[0],entry["after"])
        for a,b in zip(w,checkpoints[j]["logits"]):
            for x,y in zip(a,b):
                close(x,y)
        check(entry["match"]==(tuple(checkpoints[j]["code"]) in allowed),"wrong convergence")


def audit(folder):
    def read(name):
        return json.loads((folder/(name+".json")).read_bytes())
    for name,value in read("freeze").items():
        check(sha256((folder/name).read_bytes()).hexdigest()==value, "stale fit")
    pilot = read("pilot")
    labels, panel = [],[]
    check(len(read("inputs"))==4,"star count")
    for j,case in enumerate(read("inputs")):
        graph = pair["graph"](case["taps"])
        paths,rings = links(graph)
        check(sorted(k for _,_,k in paths)==[5]*j+[6]*(3-j), "wrong lengths")
        check(len(rings)==3 and all(len(r)==6 for r in rings.values()),"ring lengths")
        top = [i for i,row in enumerate(graph) if len(row)==2 and sum(len(graph[v]) for v in row)==5]
        check(top==case["proposals"],"student choices")
        opt,forced = independent(graph)
        check(case["auditing_only"]==dict(best=opt,forced=forced),"conditional value")
        labels.append(int(any(forced[i]!=opt for i in top)))
        check(case["bit"]==labels[-1],"lesson bit")
        panel.append([max(run(graph,top,c,rings)) for c in ALL])
    check(panel==pilot["outputs"] and labels==[0,0,0,1],"truth table")
    for mask in range(16):
        group = [c for i,c in enumerate(ALL) if
                 all(not(mask>>j&1) or labels[j]==panel[j][i] for j in range(4))]
        check(len(group)==pilot["counts"][mask],"subset count")
        if mask==14:
            check(group==[(0,3,2,0,0,1,0),(1,1,2,1,0,0,0)] and
                  list(map(list,group))==pilot["fits"], "unexpected solution")
    models = {}
    for tag,order,bits in [("learn",[1,2,3],labels),("repeat",[1,1,1],labels),
                            ("shuffle",[1,2,3],[0,0,1,0])]:
        runs = read(tag)
        check(len(runs)==5,"number of seeds")
        for seed,run_data in zip([101,211,307,401,503],runs):
            replay(run_data,bits,order,panel)
            for t,item in enumerate(run_data["versions"]):
                check(seed==item["seed"],"seed mismatch")
                if tag=="learn" or t==3:
                    models[f"{tag}-{t}-{seed}"] = item["code"]
    models["discrete"] = pilot["fits"][0]
    check(read("selected")==read("learn")[0]["versions"][3],"unregistered model choice")
    check(all(models[f"learn-3-{s}"] in pilot["fits"] for s in [101,211,307,401,503]),"failed fit")
    print("768 programs, four global bits, all subset counts and 4,320 Adam updates from archived starts verified")
    return models


if __name__=="__main__":
    audit(Path(sys.argv[1] if len(sys.argv)>1 else "results/selector"))
