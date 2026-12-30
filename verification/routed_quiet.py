"""Re-run signed experiments from individual placements, without the fitter.

The training program constructs two nonquiet reporting sites directly.
This verifier creates the full arrays with signs, identifies collisions
on the observations themselves and reconstructs every ordered comparison.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import json
import zlib

MODEL = Path("model/routed-quiet.json")
TRACE = Path("results/routed/quiet-fit.zlib")
EXPECTED = "c139c6a520c4e6538b708353d29119c8819e87665b9a17b002c42391c62b7b9f"


def check(value,message):
    if not value:
        raise ArithmeticError(message)


def pack(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def read():
    raw = MODEL.read_bytes()
    check(sha256(raw).hexdigest()==EXPECTED,"unexpected weights")
    decoder = zlib.decompressobj()
    history = decoder.decompress(TRACE.read_bytes(),200000)
    check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,"fit archive")
    parameters,log = json.loads(raw),json.loads(history)
    check(pack(parameters)==raw and pack(log)==history,"noncanonical training artifacts")
    check(len(log["stages"])==3 and log["limit"]==256,"course size")
    return parameters, log


def assignments(n):
    for route in product(range(max(3,n)),repeat=n):
        yield route[0],tuple(sum(1<<j for j,r in enumerate(route) if i==r)
                             for i in range(max(3,n)))


def evaluate(values,placements):
    signs = defaultdict(int)
    by_mask = []
    for mask in range(1<<len(values)):
        options = {sum(s) for s in product(*[(-v,v) for j,v in enumerate(values) if mask>>j & 1])}
        for x in options:
            signs[x] |= 1<<mask
        by_mask.append(sorted(options))
    zero = next((j for j in range(1,len(by_mask),2) if 0 in by_mask[j]),0)
    answers = {}
    rows = set()
    for i,masks in placements:
        for row in product(*(by_mask[m] for m in masks)):
            if answers.setdefault(row,i)!=i:
                check(zero!=0,"unequal ambiguity tests")
                return zero, set()
            x = row[i]
            for j,y in enumerate(row):
                if i!=j and x and y:
                    a = masks[i].bit_count()+masks[j].bit_count()-2
                    rows.add((a,signs[x],signs[y]))
    check(zero==0,"missed ambiguity")
    return zero,rows


def pooling(n,raw,sym):
    expected = [[x for x in range(1,1<<n) if x.bit_count()==size and x%2==odd]
                for size in range(1,n+1) for odd in (1,0)]
    expected = [g for g in expected if g]
    check(sym["groups"]==expected,"unjustified sharing")
    swaps = list(combinations(range(n),2))
    check(sym["kept"]==[list(p) for p in swaps if p[0]!=0],"swaps")
    bad = []
    for a,b in swaps:
        names = list(range(n))
        names[a],names[b] = names[b],names[a]
        move = [sum(1<<names[j] for j in range(n) if mask>>j & 1) for mask in range(1<<n)]
        symbols = {x for _,s,t in raw for x in (s,t)}
        lookup = {x:sum(1<<move[i] for i in range(1<<n) if x>>i & 1) for x in symbols}
        missing = sorted(row for row in raw if (row[0],lookup[row[1]],lookup[row[2]]) not in raw)
        check(bool(missing)==(a==0),"symmetry of comparisons")
        if missing:
            bad.append([a,b,list(missing[0])])
    check(sym["rejected"]==bad,"missing rejection witness")
    def vector(x):
        return [int(any(x>>i & 1 for i in g)) for g in expected]
    return {(b,tuple(p-q for p,q in zip(vector(x),vector(y),strict=True))) for b,x,y in raw}


def run(examples,initial,record):
    width = len(initial)
    column = tuple(range(width))
    trace = iter(record["attempts"])
    final = tuple(record["weights"])
    for level in sorted({k for k,_ in examples},reverse=True):
        all_rows = {v for k,v in examples if k<=level}
        inverse = {tuple(-d for d in v) for v in all_rows}
        both = inverse & all_rows
        if both:
            check(next(trace)==[level,list(column),"opposite",list(min(both))],"false ceiling")
            continue
        for k in range(width+1):
            for mask in combinations(column,k):
                level0,cols,kind,steps = next(trace)
                check(mask==tuple(cols) and level==level0,"missing hypothesis")
                allowed = {tuple(v[i] for i in mask) for v in all_rows}
                impossible = allowed & {tuple(-x for x in v) for v in allowed}
                if impossible:
                    check(kind=="opposite" and tuple(steps)==min(impossible),"false elimination")
                    continue
                check(kind=="fit" and len(steps)<=256,"unexplained search limit")
                weights = [initial[i] if i in mask else 0 for i in column]
                for step in steps:
                    def margin(change):
                        return sum(weights[j]*x for j,x in zip(mask,change,strict=True))
                    choice = min(allowed,key=lambda v:(margin(v),v))
                    check(margin(choice)<=0 and choice==tuple(step),"invalid correction")
                    for j,x in zip(mask,step,strict=True):
                        weights[j] += x
                check(final==tuple(weights) and record["budget"]==level,"incorrect parameters")
                check(all(sum(a*b for a,b in zip(v,weights,strict=True))>0 for v in all_rows),
                      "nonpositive gap")
                check(next(trace,None) is None,"unused attempts")
                return len(steps)
    raise ArithmeticError("training never succeeded")


def logic(terms):
    """Sufficient Boolean constraints, including unrealizable patterns."""
    weights = {(size,flag):c for size,flag,c in terms}
    check(len(weights)==len(terms) and set(weights)=={(1,1),(1,0),(2,1)},"unexpected term")
    def value(a,b,c):
        return weights[1,1]*a+weights[1,0]*b+weights[2,1]*c
    gaps = []
    # a=marked singleton, b=nuisance singleton, c=marked pair.
    # On different sites the true winner and actual rival are disjoint.
    for marked_size,a,b,c,f,g in product((1,2),*(5*[(0,1)])):
        if a and b:
            continue
        if marked_size==1:
            if not a:
                continue
        else:
            # Winner marked pair and rival nuisance singleton. If both
            # are dual-use, moving the mark between them is ambiguous.
            if not c or not f or (b and g):
                continue
        gaps.append(value(a,b,c)-value(0,f,g))
    check(min(gaps)>=1,"local theorem fails")
    return Counter(gaps)


def verify(model,log):
    previous = ()
    total = set()
    costs = []
    for (n,m),data in zip(((2,3),(3,4),(4,6)),log["stages"],strict=True):
        check((n,m)==(data["events"],data["bound"]),"wrong episode")
        raw = set()
        keys = list(map(tuple,data["evidence"]))
        check(sorted(set(keys))==keys,"incorrect evidence index")
        ids = {v:j for j,v in enumerate(keys)}
        placements = list(assignments(n))
        correct = 0
        for values,stored in zip(product(range(1,m+1),repeat=n),data["tasks"],strict=True):
            z,observed = evaluate(values,placements)
            if z:
                check(z==stored,"missing collision")
            else:
                check(stored==sorted(ids[v] for v in observed),"wrong signed comparison")
                correct += 1
                raw.update(observed)
        check(raw==set(keys),"unused evidence")
        current = pooling(n,raw,data["symmetry"])
        w = 2*n-1
        total = current | {(b,v+(0,)*(w-len(v))) for b,v in total}
        check(pack(sorted(total))==pack(data["directions"]),"changed direction pool")
        fits = data["runs"]
        start = previous+(0,)*(w-len(previous))
        updates = []
        for name,examples,before in (("warm",total,start),("cold",total,(0,)*w),
                                     ("recent",current,(0,)*w),("reversed",total,start[::-1])):
            updates.append(run(examples,before,fits[name]))
        previous = tuple(fits["warm"]["weights"])
        check(all(tuple(r["weights"])==previous for r in fits.values()),"control difference")
        check(correct=={2:6,3:22,4:226}[n],"solvable count")
        costs.append(updates)
        print(n,"events",correct,"solvable",len(raw),"rows",len(total),"directions",updates,"updates")
    check(costs==[[1,1,1,1],[4,6,6,6],[0,6,6,6]],"correction count")
    expected = [[j//2+1,1-j%2,v] for j,v in enumerate(previous) if v]
    check(model=={"terms":expected,"budget":1} and fits["warm"]["budget"]==1,"export")
    print("Local margins over the Boolean relaxation",dict(logic(expected)))


if __name__=="__main__":
    verify(*read())
