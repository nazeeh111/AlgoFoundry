"""Independent audit of the experiment-selection trial, using the standard library.

Reads the raw matrices, never the generator or the program search. Computes
conditional optima by leaf exchanges. Reconstructs the committee by types.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import gzip
import json
import runpy
import sys

module = runpy.run_path(str(Path(__file__).with_name("selector.py")))
links, run, check = (module[x] for x in ("links","run","check"))


def from_rows(rows, digest):
    columns = defaultdict(list)
    terms = []
    for v, row in enumerate(rows):
        check(row and sorted(set(row))==row, "invalid matrix")
        for i in row:
            columns[i].append(v)
            terms.append([v,i,0,0,0])
    check(set(columns)==set(range(len(columns))), "missing input")
    obj = dict(n=len(columns), m=len(rows), name="cycle-blocks", edges=terms)
    payload = json.dumps(obj,sort_keys=True,separators=(",",":")).encode()
    check(sha256(payload).hexdigest()==digest, "wrong raw matrix")
    pairs = defaultdict(list)
    for x,r in columns.items():
        for a in combinations(r,2):
            pairs[a].append(x)
    tiles = []
    for (r,s),cols in pairs.items():
        check(len(cols)<=2, "not linear")
        if len(cols)==2:
            tiles.append((*sorted(cols),r,s))
    tiles.sort()
    adj = [set() for _ in tiles]
    shared = defaultdict(list)
    for i,(x,y,u,v) in enumerate(tiles):
        for a in (x,y):
            for b in (u,v):
                shared[a,b].append(i)
    for indices in shared.values():
        check(len(indices)<=2,"entry multiplicity")
        if len(indices)==2:
            a,b = indices
            check(b not in adj[a],"overlap")
            adj[a].add(b)
            adj[b].add(a)
    return adj


def canon(paths, loops):
    tree = defaultdict(dict)
    for u,v,n in paths:
        tree[u][v]=tree[v][u]=n
    check(len(paths)+1==len(tree) and all(len(r) in [1,3] for r in tree.values()), "shape")
    check({v for v in tree if len(tree[v])==1}==set(loops), "missing loop")
    # Peel leaves simultaneously to find the one or two unweighted centers.
    remaining = set(tree)
    while len(remaining)>2:
        edge = {i for i in remaining if len(remaining.intersection(tree[i]))<2}
        check(bool(edge), "cycle in skeleton")
        remaining -= edge
    def rooted(v,parent):
        return (loops.get(v,0), tuple(sorted((n,rooted(j,v)) for j,n in tree[v].items() if j!=parent)))
    return min(rooted(v,None) for v in remaining)


def forest_labels(g,rings):
    """Force one vertex at a time, independent of the rerooting recurrence."""
    removed = set(rings)
    for values in rings.values():
        removed.update(values)
    tree = {v:row-removed for v,row in enumerate(g) if v not in removed}
    offset = sum(len(row)//2 for row in rings.values())
    def value(exclude):
        remaining = tree.keys()-exclude
        degree = {v:len(tree[v]&remaining) for v in remaining}
        stack = [v for v in remaining if degree[v]<2]
        kept = 0
        while stack:
            x = stack.pop()
            if x not in remaining:
                continue
            kept += 1
            erase = {x} | (tree[x]&remaining)
            remaining -= erase
            for v in erase:
                for u in tree[v]&remaining:
                    degree[u] -= 1
                    if degree[u]==1:
                        stack.append(u)
        check(not remaining, "not a forest")
        return kept+offset
    best = value(set())
    forced = [best]*len(g)
    for v in tree:
        forced[v] = 1+value(tree[v]|{v})
    for v in rings:
        forced[v] = value(g[v]-removed)
    return best,forced


def vote(tag,idx):
    prog, coef = divmod(idx,625)
    w = [(coef//(5**j))%5-2 for j in (3,2,1,0)]
    flag = 0
    d,s,m = tag
    if prog:
        rounds, code = divmod(prog-1,72)
        degree, code = divmod(code,18)
        pair, test = divmod(code,3)
        l,r = list(combinations(range(4),2))[pair]
        row = [1,d,d,d-int(rounds==5 and m)]
        a,b = row[l],row[r]
        flag = int(d==degree+1 and (a<b,a==b,a>b)[test])
    return (w[0]+flag*w[2])*d+(w[1]+flag*w[3])*s


def committee(ids):
    tags = [(2,4,0),(2,5,0),(2,4,1),(2,5,1),(3,6,0)]
    patterns = []
    for idx in ids:
        scores = [vote(t,idx) for t in tags]
        patterns.append(tuple(q for q,x in enumerate(scores) if x==max(scores)))
    check(patterns[0]==(1,3),"wrong student")
    columns = {}
    for t,tag in enumerate(tags):
        # Encode vote column in network byte order, matching the record.
        bits = "".join("1" if t in p else "0" for p in patterns)
        bits += "0"*((-len(bits))%8)
        columns[tag] = int(bits,2).to_bytes(len(bits)//8,"big")
    return tags,patterns,columns


def matching_baseline(paths,rings):
    """Build even components by graph search. Match odd neighbors by augmentation."""
    hubs = {v for a,b,_ in paths for v in (a,b)}
    even = {i:set() for i in hubs}
    for a,b,k in paths:
        if not k%2:
            even[a].add(b)
            even[b].add(a)
    region = {}
    for a in hubs:
        if a in region:
            continue
        work = [a]
        region[a] = a
        while work:
            for v in even[work.pop()]:
                if v not in region:
                    region[v] = a
                    work.append(v)
    free = set(region.values())-{region[u] for u in rings}
    adj = {r:set() for r in free}
    for i,j,k in paths:
        u,v = region[i], region[j]
        if k%2 and u in free and v in free:
            check(u!=v,"loop after contraction")
            adj[u].add(v)
            adj[v].add(u)
    color = {}
    for a in free:
        if a in color:
            continue
        color[a] = 0
        todo = [a]
        while todo:
            u = todo.pop()
            for v in adj[u]:
                if v not in color:
                    color[v] = 1-color[u]
                    todo.append(v)
                check(color[v]!=color[u],"not bipartite")
    taken = {}
    def match(v,seen):
        for j in adj[v]:
            if j in seen:
                continue
            seen.add(j)
            if j not in taken or match(taken[j],seen):
                taken[j] = v
                return True
        return False
    for v in free:
        if not color[v]:
            match(v,set())
    return int(2*len(taken)!=len(free))


def check_matrix(case, rows, programs, ids, table):
    g = from_rows(rows,case["matrix_sha256"])
    paths,rings = links(g)
    spec = case["spec"]
    sizes = {i:1+len(s) for i,s in rings.items()}
    check(min(sizes.values())>=19 and min(z for _,_,z in paths)>=5,"short member")
    check(canon(paths,sizes)==canon(spec["links"],dict(enumerate(spec["cycles"],spec["n"]))),
          "incidence realization differs from proposed graph")
    best,forced = forest_labels(g,rings)
    check( (best,forced)==(case["best"],case["forced"]), "incorrect labels")
    tags,patterns,columns = table
    hidden = set.union(*rings.values())
    keys = [(len(row),sum(len(g[v]) for v in row),int(i in hidden)) for i,row in enumerate(g)]
    check(set(keys)==set(tags) and len(g)==case["actions"], "missing type")
    top = [i for i,t in enumerate(keys) if t[1]==5]
    check(top==case["proposals"], "wrong winners")
    packed = b"".join(sorted(columns[key] for key in keys))
    check(sha256(packed).hexdigest()==case["vote_sha256"],"vote pattern")
    bad = {tags.index(keys[v]) for v,a in enumerate(forced) if a<best}
    live = [i for i,t in zip(ids,patterns) if not bad.intersection(t)]
    check(len(live)==case["remaining"] and live[0]==case["winner"], "wrong teacher effect")
    succeeds = any(forced[v]<best for v in top)
    check((case["success"],len(live),live[0])==(True,90,241438) if succeeds else
          not case["success"] and live[0]==1338, "one-query claim")
    classes = Counter(patterns)
    d = (len(ids)**2-sum(n*n for n in classes.values()))//2
    odd = set(v for u,w,l in paths for v in [u,w] if l%2==0)
    # A mandatory ordinary junction is equivalent to an unsafe top action.
    interior = [v for v,ns in enumerate(g) if len(ns)==3 and v not in rings]
    evens = len(set(interior)-odd)
    missing = matching_baseline(paths,rings)
    check(bool(missing)==succeeds,"matching disagrees with measured hazards")
    estimates = dict(uniform=0,largest=len(g),disagreement=d,distinct=len(classes)*(len(classes)-1)//2,
                     odd_count=evens,matching=missing)
    values = {c:run(g,top,c,rings) for c in set(tuple(t) for t in programs.values())}
    for name,code in programs.items():
        estimates[name] = max(values[tuple(code)])
    check(estimates==case["estimates"],"selector/control prediction")
    check(case["gates"]==values[tuple(programs["learn-3-101"])]==
          [int(forced[v]<best) for v in top], "incorrect gate")
    return sorted(sizes.values()),sorted(k for _,_,k in paths)


def audit(root):
    folder = root/"selector-test"
    read = lambda path: json.loads(path.read_bytes())
    raw = json.loads(gzip.decompress((root/"selector-matrices.json.gz").read_bytes()))
    check(len(raw)==192,"raw matrix count")
    summary = read(folder/"summary.json")
    check(summary["key"]=="fb9fef391ac8df1895841f891354f07dbb5621eb","registered seed")
    models = module["audit"](root/"selector")
    check(models==summary["programs"], "changed programs")
    ids = read(root/"growth/source.json")["initial_ids"]
    check(len(ids)==822 and ids[0]==1338,"wrong version space")
    voters = committee(ids)
    count = 0
    for regime in ("structured","random"):
        totals = Counter()
        for family in ("chain","fork","double"):
            cases = read(folder/(regime+"-"+family+".json"))
            check(len(cases)==8,"pool count")
            for i,pool in enumerate(cases):
                check([pool[t] for t in ("regime","family","index")]==[regime,family,i],"case id")
                test = pool["instances"]
                check(len(test)==4 and len({r["vote_sha256"] for r in test})==1,"unmatched pool")
                shapes = []
                for j,instance in enumerate(test):
                    matrix = raw.pop(f"{regime}-{family}-{i}-{j}")
                    shapes.append(check_matrix(instance,matrix,models,ids,voters))
                    count += instance["actions"]
                check(all(s==shapes[0] for s in shapes),"unbalanced lengths")
                if regime=="structured":
                    check(sum(t["success"] for t in test)==1,"nonunique decisive query")
                expected = {}
                for k in test[0]["estimates"]:
                    top = max(a["estimates"][k] for a in test)
                    chances = [a["success"] for a in test if a["estimates"][k]==top]
                    expected[k] = str(Fraction(sum(chances),len(chances)))
                expected["oracle"] = str(int(any(x["success"] for x in test)))
                check(expected==pool["chances"],"query mean")
                totals.update({name:Fraction(x) for name,x in expected.items()})
            print("replayed",regime,family,flush=True)
        check({k:str(v/24) for k,v in totals.items()}==summary["groups"][regime],"pooled rates")
    check(not raw, "extra matrix")
    plain = read(folder/"trees.json")
    errors = Counter()
    total = 0
    check(len(plain["cases"])==128,"tree panel")
    for n,row in enumerate(plain["cases"],32):
        g = list(map(set,row["adj"]))
        check(len(g)==n and sum(map(len,g))==2*(n-1) and max(map(len,g))<=4 and
              all(i in g[j] for i,ns in enumerate(g) for j in ns), "not tree")
        pairs = [i for i,a in enumerate(g) if len(a)==2]
        check(pairs==row["proposals"] and pairs,"missing probes")
        alpha,labels = forest_labels(g,{})
        mistakes = [int(labels[i]!=alpha) for i in pairs]
        check(mistakes==row["blocked"]==row["predicted"],"tree answer")
        total += len(pairs)
        cache = {c:run(g,pairs,c,{}) for c in set(map(tuple,models.values()))}
        for name,code in models.items():
            errors[name] += sum(u!=v for u,v in zip(mistakes,cache[tuple(code)]))
    check(plain["errors"]==dict(errors) and total==plain["count"],"tree denominator")
    print("verified 192 matrices,",count,"conditional labels and",total,"moves on 128 trees")


if __name__=="__main__":
    audit(Path(sys.argv[1] if len(sys.argv)>1 else "results"))
