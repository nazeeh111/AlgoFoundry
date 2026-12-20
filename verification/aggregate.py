"""Independent check of matched teaching with an unknown final operation.

Rebuild the exhaustive paired search using even-component forests, and count
separating settings using bitsets. Reevaluate nominated examples directly
from the two-incidence input artifacts and replay optimization.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import product
import gzip
import json
from pathlib import Path
import runpy
import sys

queries = runpy.run_path(str(Path(__file__).with_name("queries.py")))
sel = queries["module"]
check = sel["check"]


def read(path):
    return json.loads(path.read_bytes())


def reduce_counts(tally, readout, operation):
    n = sum(tally)
    positives = sum(x*b for x,b in zip(tally,readout))
    if n==1:
        return positives
    return int((0,positives==n,positives%2,positives>0,(n-1+positives)%2,1)[operation])


@lru_cache(None)
def bitmap(freq):
    value = 0
    for mask in product((0,1),repeat=4):
        for op in [1,2,3,4]:
            value = (value<<1) | reduce_counts(freq,mask,op)
    return value


def branch_tallies(n,edges):
    # Only a negating unary map can detect a changed branch length.
    # Fix the anchor state to zero. Its complement is a bijection.
    out = []
    ns = defaultdict(list)
    for a,b,k in edges:
        ns[a].append((b,k))
        ns[b].append((a,k))
    for table in product((0,1),repeat=3):
        @lru_cache(None)
        def send(a,b):
            if a>=n:
                return 0
            t = sum(send(x,a)^int(k==6) for x,k in ns[a] if x!=b)
            return table[t]
        counts = [0,0,0,2*(n+2)]
        for u,v,k in edges:
            x,y = send(u,v),send(v,u)
            counts[x+(y^(k%2))] += 1
            counts[y+(x^(k%2))] += 1
        send.cache_clear()
        out.append(tuple(counts))
    return out


def matching(n,edges):
    """Evaluate all components by deleting leaves of the reduced forest."""
    groups = [{v} for v in range(2*n+2)]
    for a,b,k in edges:
        if k==6:
            i = next(i for i,g in enumerate(groups) if a in g)
            j = next(i for i,g in enumerate(groups) if b in g)
            groups[i] |= groups[j]
            del groups[j]
    pos = {v:i for i,g in enumerate(groups) if max(g)<n for v in g}
    graph = {i:set() for i in pos.values()}
    for a,b,k in edges:
        if k==5 and a in pos and b in pos:
            graph[pos[a]].add(pos[b])
            graph[pos[b]].add(pos[a])
    size = len(graph)
    matched = 0
    while graph:
        u = next(i for i,s in graph.items() if len(s)<2)
        ns = graph.pop(u)
        if ns:
            v, = ns
            for w in graph.pop(v)-{u}:
                graph[w].remove(v)
            matched += 1
    cost = 9*(n+2)+sum(k//2 for _,_,k in edges)+size-matched
    return cost, int(size!=2*matched)


def topology(n,name):
    if name=="chain":
        tree = [(i,i+1) for i in range(n-1)]
    else:
        tree = [(0,1),(0,2),(0,3)]+([(3,4)] if n==5 else [])
    t = n
    for x in range(n):
        while sum(x in e for e in tree)<3:
            tree.append((x,t))
            t += 1
    return tree


def inventory():
    cases = []
    for n,name in [(1,"chain"),(2,"chain"),(3,"chain"),(4,"chain"),(4,"fork"),(5,"chain"),(5,"fork")]:
        tree = topology(n,name)
        groups = defaultdict(lambda: ([],[]))
        yes = 0
        for pattern in product([5,6],repeat=len(tree)):
            mask = sum(1<<i for i,k in enumerate(pattern) if k==6)
            edges = [(a,b,k) for (a,b),k in zip(tree,pattern)]
            best,truth = matching(n,edges)
            yes += truth
            value = 0
            for x in branch_tallies(n,edges):
                value = (value<<64) | bitmap(x)
            groups[pattern.count(6),best][truth].append((mask,value))
        counts = Counter()
        unique = []
        for (w,cost),(negative,positive) in groups.items():
            for i,u in negative:
                for j,v in positive:
                    size = 2*(v&~u).bit_count()
                    counts[size] += 1
                    if size==2:
                        unique.append([w,i,j,cost])
        cases.append(dict(n=n,shape=name,assignments=2**len(tree),positive=yes,
                          pairs=sum(counts.values()),unique=len(unique),first=min(unique,default=None),
                          histogram={str(q):c for q,c in counts.items()}))
    return cases


def direct(graph,proposals,rings):
    """Unpack every assignment using actual individual edges, no parity formula."""
    excluded = set.union(*rings.values())
    body = {v:ns-excluded for v,ns in enumerate(graph) if v not in excluded}
    tallies = []
    for a in [0,1]:
        for b in product([0,1],repeat=3):
            for f in product([0,1],repeat=2):
                @lru_cache(None)
                def send(v,parent):
                    if v in rings:
                        return a
                    choices = [send(u,v) for u in body[v] if u!=parent]
                    check(len(choices) in (1,2),"unexpected arity")
                    return b[sum(choices)] if len(choices)==2 else f[choices[0]]
                counts = Counter(3 if v in excluded else sum(send(u,v) for u in body[v]) for v in proposals)
                tallies.append([counts[k] for k in range(4)])
                send.cache_clear()
    return tallies


def pair_check(root,n):
    stored = read(root/"aggregate"/f"pair-{n}.json")
    samples = stored["query"]["instances"]
    check(len(samples)==2 and samples[0]["vote_sha256"]==samples[1]["vote_sha256"], "different votes")
    ids = read(root/"growth/source.json")["initial_ids"]
    table = queries["committee"](ids)
    models = read(root/"selector-test/summary.json")["programs"]
    full = []
    factored = []
    codes = list(product(*(range(n) for n in sel["N"]+(6,))))
    for j,item in enumerate(samples):
        check(item["success"]==bool(j),"wrong label")
        rows = item["rows"]
        queries["check_matrix"](item,rows,models,ids,table)
        g = queries["from_rows"](rows,item["matrix_sha256"])
        paths,rings = sel["links"](g)
        spec = item["spec"]
        inner = topology(n,"chain")
        check(spec["links"]==[[a,b,5+((stored["inputs"][j]>>i)&1)] for i,(a,b) in enumerate(inner)],
              "wrong nominated design")
        check(item["best"]==[62,89][n==5],"optimum")
        scalar = sel["pair"]["graph"](item["taps"])
        other,r = sel["links"](scalar)
        check(queries["canon"](other,{u:1+len(a) for u,a in r.items()})==
              queries["canon"](paths,{u:1+len(a) for u,a in rings.items()}),"invalid scalar transfer")
        sel["pair"]["expand"](item["program"],item["taps"],item["best"])
        p = item["proposals"]
        freq = direct(g,p,rings)
        check(freq==stored["tallies"][j],"raw unshared messages")
        full.append([reduce_counts(t,m,o) for t in freq for m in product([0,1],repeat=4)
                     for o in range(6)])
        # Check the learned shared-operation grammar by an independent interpreter.
        z = []
        for c in sel["ALL"]:
            bits = sel["run"](g,p,c,rings)
            q = bits.count(1)
            z.extend(reduce_counts([len(p)-q,q],[0,1],o) for o in range(6))
        factored.append(z)
    target = [0,1]
    matches = [list(c) for i,c in enumerate(codes) if [r[i] for r in factored]==target]
    exact = [list(c) for i,c in enumerate(product(range(2),range(8),range(4),range(16),range(6)))
             if [r[i] for r in full]==target]
    check(stored["bits"]==target and stored["fits"]==matches and stored["full"]==exact,"full version lists")
    check((len(exact),len(matches))==((2,2) if n==5 else (42,24)),"wrong fit count")
    return factored


def reuse(root,results):
    groups = set(results.values())
    count = Counter()
    errors = {code: Counter() for code in groups}
    def compare(graph,top,rings,truth,label,step):
        for c in groups:
            bits = sel["run"](graph,top,c[:-1],rings)
            for i in range(0,len(bits),step):
                votes = bits[i:i+step]
                z = votes[0]
                for x in votes[1:]:
                    z = sel["OPERATIONS"][c[-1]][z+x]
                errors[c][label] += int(z!=max(truth[i:i+step]))
        count[label] += (len(top)+step-1)//step
    raw = json.loads(gzip.decompress((root/"selector-matrices.json.gz").read_bytes()))
    for filename in sorted((root/"selector-test").glob("*-*.json")):
        for row in read(filename):
            for i,item in enumerate(row["instances"]):
                name = filename.stem+f'-{row["index"]}-{i}'
                g = queries["from_rows"](raw[name],item["matrix_sha256"])
                _,rings = sel["links"](g)
                top = item["proposals"]
                compare(g,top,rings,[int(item["forced"][i]<item["best"]) for i in top],"matrix",len(top))
    for case in read(root/"selector-test/trees.json")["cases"]:
        for label,step in [("tree",len(case["proposals"])),("four",4),("single",1)]:
            compare(list(map(set,case["adj"])),case["proposals"],{},case["blocked"],label,step)
    recorded = read(root/"aggregate/reuse.json")
    check(recorded["denominators"]==dict(count) and
          recorded["errors"]=={k:dict(errors[c]) for k,c in results.items()},"transfer checks")
    print("retrospective query counts",dict(count),flush=True)


def audit(root):
    data = root/"aggregate"
    counts = inventory()
    check(counts==read(data/"search.json"),"search disagreement")
    print(sum(c["pairs"] for c in counts),"matched pairs,",sum(c["unique"] for c in counts),
          "identifying pairs verified",flush=True)
    models = {}
    for n in [5,3]:
        panel = pair_check(root,n)
        for tag,order in [("joint",[0,1]),("reverse",[1,0]),("positive",[1,1]),
                          ("negative",[0,0]),("flip",[0,1])]:
            if n==3 and tag not in ("joint","reverse"):
                continue
            records = read(data/f"{n}-{tag}.json")
            check(len(records)==5,"seed count")
            for seed,r in zip([101,211,307,401,503],records):
                check(all(v["seed"]==seed for v in r["versions"]),"incorrect seed")
                sel["replay"](r,[1,0] if tag=="flip" else [0,1],order,panel,sel["N"]+(6,))
                models[f"{n}-{tag}-{seed}"] = tuple(r["versions"][-1]["code"])
        print("verified",n,"junction pair and all fitted weights",flush=True)
    check(read(data/"selected.json")==read(data/"5-joint.json")[0]["versions"][-1],"wrong release")
    reuse(root,models)


if __name__=="__main__":
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results"))
