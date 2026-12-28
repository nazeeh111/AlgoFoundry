"""Independent replay of all blinded choices and all paid readings.

No imports from the learner, input generator, geometry or pricing code.
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import comb, isqrt, lcm
from pathlib import Path
import json
import runpy
import zlib

GROUPS = ("sparse", "diffuse", "polynomial", "rational")
WIDTH = (3, 5, 7, 11, 13, 17)
METHODS = ("learned", "initial", "field", "normalized", "second", "words", "last", "reverse", "no_prediction",
           "neural", "snapped", "lookup", "position_shift", "magnitude", "random", "feedback", "classical")


def insist(test, label):
    if not test:
        raise ValueError(label)


def pack(v):
    return (json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def tag(v):
    return sha256(pack(v)).hexdigest()


def draw(seed, name):
    serial = 0

    def get(limit):
        nonlocal serial
        h = sha256((seed+"/"+name+"/"+str(serial)).encode()).hexdigest()
        serial += 1
        return int(h, 16) % limit

    return get


def settings(seed, kind, number):
    name = kind+"-"+str(number).zfill(2)
    get = draw(seed, name)
    high = number // 32
    if kind in ("polynomial", "rational"):
        degree = 24+get(9) if high else 7+get(6)
        p, q = (((2,5),(5,2),(1,4),(4,1)), ((2,11),(11,2),(1,7),(7,1)))[high][number % 4]
        diff = [[get(19)-9 for i in range(degree+1)] for _ in WIDTH]
        weight = [1+(get(17) if kind == "rational" else 0) for i in range(degree+1)]
        return [name, p, q, weight, diff]
    marked = 2*(1+high+number % 2)
    k = 7+3*high+get(2)
    d = k+marked
    indices = list(range(d))
    D = 0
    for _ in range(marked):
        D |= 1 << indices.pop(get(len(indices)))
    if kind == "diffuse":
        t = [[get(5)-2 for _ in range(k+1)] for v in WIDTH]
        if any(all(not add(row[:j+1]) for row in t) for j in range(k)):
            t[get(6)] = [1]*(k+1)
    else:
        differences = []
        for i in range(k+1):
            row = [0]*6
            row[get(6)] = (-2,-1,1,2)[get(4)]
            differences.append(row)
        t = [[] for _ in WIDTH]
        while differences:
            for col, a in zip(t, differences[0]):
                col.append(a)
            differences = [[q-p for p,q in zip(x,y)] for x,y in zip(differences, differences[1:])]
    return [name, d, marked, D, t]


def add(values):
    while len(values) > 1:
        values = [a+b for a,b in zip(values, values[1:])]
    return values[0]


def integer_row(n, p, q):
    return [comb(n, i)*q**i*p**(n-i) for i in range(n+1)]


def neural_ratio(params, x, i, p, q, snap):
    def close(a,b):
        whole, remainder = divmod(abs(a), b)
        return (whole+(2*remainder >= b))*(-1 if a < 0 else 1)
    scale = 10**12
    u = close(scale*(x-2*i-1), x+1)
    v = close(scale*(q-p), p+q)
    w = params["weights"]
    h = 0
    for a,b,c in zip(w[::3], w[1::3], w[2::3], strict=True):
        z = close(a*u+b*v, 10**6)
        h += c*z*isqrt(scale**2+z**2)
    h = max(-32*scale, min(32*scale, close(h, 10**18)))
    a = scale+close(h, 16777216)
    for _ in range(24):
        a = (a*a+scale//2)//scale
    g = min(scale-1, max(1, close(a*scale, a+scale)))
    ratio = Fraction(g,scale)
    if snap:
        d = 2*x*max(p,q)
        ratio = min(1-Fraction(1,d), max(Fraction(1,d), ratio.limit_denominator(d)))
    return ratio/(1-ratio)


def replay_models():
    bank = json.loads(Path("results/cancellation/training.json").read_bytes())
    growing = bank["growing"]
    top = json.loads(Path("model/cancellation.json").read_bytes())
    neural = json.loads(Path("model/cancellation-net.json").read_bytes())
    rules = {"learned": top, "initial": growing["programs"][0],
             "field": growing["programs"][7], "second": growing["programs"][10]}
    for method, run in [("last","expanded_only"),("words","words_only"),
                        ("reverse","reverse"),("no_prediction","no_prediction")]:
        rules[method] = bank[run]["programs"][-1]
    for name in ("second", "last", "words", "reverse", "no_prediction"):
        insist(rules[name] == top, "program control mismatch")
    memory = []
    for stage, (n, i, p, q), trials, version in growing["history"]:
        a, b, label = trials[-1]
        insist(label == 1, "missing success")
        memory.append((Fraction(2*i+1,n), Fraction(2*p,p+q), n, Fraction(a,b)))

    @lru_cache(None)
    def vector(mode, n, p, q):
        if mode == "position_shift":
            coeff = vector("learned", n, p, q)
            return coeff[1:]+coeff[:1]
        if mode in ("classical","normalized"):
            return integer_row(n, p, q)
        if mode in ("magnitude", "random", "feedback"):
            return None
        if mode not in rules:
            result = [Fraction(1)]
            for i in range(n):
                if mode == "lookup":
                    a, b = Fraction(2*i+1,n), Fraction(2*p,p+q)
                    ratio = min(memory, key=lambda r:
                                (abs(a-r[0])+abs(b-r[1]), abs(n-r[2])))[3]
                else:
                    insist(mode in ("neural","snapped"), "unknown fitted control")
                    ratio = neural_ratio(neural, n, i, p, q, mode == "snapped")
                result.append(result[-1]*ratio)
            factor = lcm(*(v.denominator for v in result))
            return [int(v*factor) for v in result]
        rule = rules[mode]
        if rule == top:
            return integer_row(n,p,q)
        if mode == "initial":
            return [1]*(n+1)
        insist(mode == "field", "unrecognized checkpoint")
        # The first fit implicitly assumes p+q=3. Nonpositive steps abstain.
        return integer_row(n,p,3-p) if p < 3 else None

    def rank(seed, name, mode, n, p, q, data, log):
        if mode == "random":
            stream = draw(seed+"/"+name, str(n))
            idx = list(range(6))
            return [idx.pop(stream(j)) for j in range(6,0,-1)]
        row = vector(mode,n,p,q)
        keys = []
        for j, z in enumerate(data):
            vals = z[:n+1]
            if mode == "feedback":
                f = [ok for a, ok in log if a == j]
                key = (Fraction(1+sum(f), 2+len(f)), sum(map(abs, vals)))
            elif mode == "magnitude":
                key = (sum(map(abs, vals)),)
            else:
                key = (abs(sum(x*y for x,y in zip(vals, row, strict=True))) if row else 0,)
            keys.append(key)
        return sorted(range(6), key=keys.__getitem__, reverse=True)
    return rank


# Physical panel geometry. Find the next available odd row by scanning
# in order. This code does not use the placement function of the model.
TABLE = [[] for _ in range(7)]
NEXT = 1


def arrange(d, m, tapes):
    global NEXT
    charge = [(-1 if i%2 == 0 else 1)-sum(l) for i,l in enumerate(zip(*tapes))]
    pos = [max(0,*l) for l in tapes+[charge]]
    needed = [a-min(0,*b) for a,b in zip(pos,tapes+[charge])]
    while any(len(t)<r for t,r in zip(TABLE,needed)):
        owners = [j for j,v in enumerate(WIDTH) if NEXT%v == 0]
        if len(owners)<2:
            TABLE[owners[0] if owners else 6].append(NEXT)
        NEXT += 2
    R = max(t[r-1] for t,r in zip(TABLE,needed) if r)
    power = 1
    while power < 64*(R+1)*(R+d+2):
        power *= 2
    side = power//2
    valley = power+2*R*m - side - (4*d+2*(R+1))*R-sum(pos)+R+1
    insist(side-4*(R+d)-2>2*R*(d-m) and valley-R-1>2*R*(d-m), "short arm")

    @lru_cache(None)
    def prices(size, v):
        column = []
        # Number of full regular rows and number changed by one at source.
        l = R//v
        odd = sum(pos) if v == 1 else pos[WIDTH.index(v)]
        tail = len(range((l+1)*v, valley, v))
        for t in range(d-size+1):
            start, end = 4*(R+1-v+d-t), 4*(R+1-l*v+d-t)
            column.append(side + (start+end)*l//2 + odd + tail + int(t == 0))
        ordinary = add(column)
        k = d-m-size
        if k < 0:
            changed = 0
        elif v == 1:
            changed = add([(-1 if i%2 == 0 else 1) for i in range(k+1)])
        else:
            changed = add(tapes[WIDTH.index(v)][:k+1])
        return ordinary, changed
    return R, power << d, power << m, prices


def check_layout(record, case, rank, seed):
    name, d, m, D, taps = case
    R, cap, target, price = arrange(d,m,taps)
    insist(record[:3] == [R, cap, target], ("geometry", name))
    k = d-m
    methods = record[-1]
    insist(set(methods) == {a+"-"+b for a in METHODS for b in ("paid","blind")}, "layout roster")
    width = -(-d//m)
    for method, result in methods.items():
        mode, policy = method.split("-")
        trace = []
        past = []
        tested = {}

        def hit(pool):
            j = len(pool)
            if not j or j>k:
                return bool(pool)
            mask = sum(2**x for x in pool)
            v = 1
            if j != k:
                if j not in tested:
                    order = rank(seed, name, mode, k-j, 1, 1, taps, past)
                    for index in order:
                        v = WIDTH[index]
                        if policy == "blind":
                            break
                        base, diff = price(j,v)
                        trace.append(["control",j,v,base+diff])
                        past.append((index,bool(diff)))
                        if diff:
                            break
                    tested[j] = v
                v = tested[j]
            base, diff = price(j,v)
            observed = base+(diff if mask & D == 0 else 0)
            trace.append(["target",mask,v,observed])
            return observed == base

        marked = set()
        for start in range(0,d,width):
            items = list(range(start,min(start+width,d)))
            while len(marked)<m and hit(items):
                items2 = items[:]
                while len(items2)>1:
                    mid = len(items2)//2
                    items2 = items2[:mid] if hit(items2[:mid]) else items2[mid:]
                v, = items2
                marked.add(v)
                items.remove(v)
        insist(len(marked) == m, "invalid marked set")
        guess = sum(2**j for j in marked)
        full = (1<<d)-1
        b, delta = price(k,1)
        insist(b == target+1 and delta == -1, "target")
        trace.append(["verify", full-guess,1,b-(guess==D)])
        certified = guess == D
        h = target if certified else (power_of_two(cap,d)-4*R)*(1<<m)+target+1
        count = sum(x[0] != "control" for x in trace)
        insist(count <= m*(2+(width-1).bit_length()) and
                len(trace) <= count+width*6, "resource bound")
        insist(policy != "paid" or certified, "uncertified outcome")
        insist(result == [int(certified),h,count,len(trace),trace], ("layout",name,method))
    price.cache_clear()


def power_of_two(cap,d):
    insist(cap % (1<<d) == 0, "capacity shape")
    return cap >> d


def check_curve(record, case, rank, seed):
    name, p, q, u, tapes = case
    n = len(u)-1
    weighted = [[a*b for a,b in zip(z,u)] for z in tapes]
    w = integer_row(n,p,q)
    labels = [abs(sum(a*b for a,b in zip(w,z))) for z in weighted]
    insist(record[0] == labels, "curve truth")
    insist(set(record[1]) == {a+"-"+b for a in METHODS for b in ("weighted","raw")}, "curve roster")
    for label in record[1]:
        mode, flag = label.split("-")
        j = rank(seed, name, mode, n,p,q, weighted if flag=="weighted" else tapes, [])[0]
        insist(record[1][label] == [j,int(labels[j] == max(labels))], ("curve", name, label))


def verify(root, pilot=False):
    expected = (root/"study.json").read_bytes()
    meta = json.loads(expected)
    lock = runpy.run_path("tools/reduction_lock.py")
    seed = "public-development-v1" if pilot else lock["history"]()
    insist(meta["seed"] == seed and meta["cases"] == (16 if pilot else 256), "wrong input set")
    raw = (root/"history.zlib").read_bytes()
    insist(sha256(raw).hexdigest() == meta["transcript"], "transcript hash")
    dec = zlib.decompressobj()
    src = dec.decompress(raw, 8*1024*1024)
    insist(dec.eof and not dec.unused_data and not dec.unconsumed_tail, "invalid archive")
    bundle = json.loads(src)
    insist(src == pack(bundle), "noncanonical record")
    if not pilot:
        lock["check_journal"](seed, bundle)
    cases = [settings(seed, f, i) for f in GROUPS
             for i in ((0,1,62,63) if pilot else range(64))]
    insist(set(bundle) == {"inputs","histories"} and pack(cases) == pack(bundle["inputs"])
            and tag(cases) == meta["tasks"], "task identity")
    keys = {tag(r[1:]) for r in cases}
    insist(len(keys) == len(cases) and set(bundle["histories"]) == {r[0] for r in cases},
            "task repetition or omission")
    if not pilot:
        insist(not keys.intersection(tag(settings("public-development-v1", f, i)[1:])
                                     for f in GROUPS for i in (0,1,62,63)), "development match")
        old = []
        for f in GROUPS[2:]:
            for i in (0,1,62,63):
                entry = settings("public-development-v1",f,i)
                entry[1:3] = (((2,5),(5,2),(4,7),(7,4)), ((7,11),(11,7),(13,5),(5,13)))[i//32][i%4]
                old.append(tag(entry[1:]))
        insist(not keys.intersection(old), "prior development match")
    rank = replay_models()
    # Verify the canonical polynomial binding instead of relying only
    # on the project's assertion of an equivalent formula.
    proof = runpy.run_path("verification/cancellation.py")
    data = proof["run"]()
    insist(pack(data) == Path("results/cancellation/verification.json").read_bytes(),
            "upstream fit not certified")
    totals = {}
    observed = Counter()
    for case in cases:
        name = case[0]
        f, index = name.split("-")
        record = bundle["histories"][name]
        if f in GROUPS[:2]:
            check_layout(record, case, rank, seed)
        else:
            check_curve(record, case, rank, seed)
        for method, r in record[-1].items():
            observed["decisions"] += 1
            for group in (f, f+("-shift" if int(index)>=32 else "-regular")):
                c = totals.setdefault(group,{}).setdefault(method, Counter())
                if f in GROUPS[:2]:
                    s, h, reads, paid, log = r
                    c.update(tasks=1, exact=s, entries=h, target=reads, calls=paid)
                else:
                    j, s = r
                    c.update(tasks=1, exact=s, retained_ppm=1000000*record[0][j]//max(record[0]), calls=1)
        if f in GROUPS[:2]:
            observed["readings"] += sum(v[3] for v in record[-1].values())
    expected_meta = dict(cases=len(cases), seed=seed, tasks=tag(cases),
                         transcript=sha256(raw).hexdigest(), totals=totals)
    insist(pack(expected_meta) == expected, "summary mismatch")
    return dict(**observed, cases=len(cases), summary=sha256(expected).hexdigest())


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--development", type=Path)
    args = p.parse_args()
    print(pack(verify(args.development or Path("results/reduction"), bool(args.development))).decode(), end="")
