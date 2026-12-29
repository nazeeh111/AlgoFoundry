"""Independent arithmetic for the response-search experiment.

No import from discovery, training, generation or policy code. All valid
scales are checked by scalar evaluation or exact vector operations. The
score is reconstructed from a separate description of each measurement.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from math import comb, isqrt
from pathlib import Path
import json
import zlib

FAMILIES = (("translation", "composition", "square"),
            ("walk", "return", "bessel"),
            ("partitions", "product", "alternating", "coupled", "varying"))
NAMES = """time lag period period_to_lag period_divides_lag period_divides_time
period_divides_order lag_one_period lag_one time_zero time_one lag_period_less_one
lag_period_plus_one order_last_residue time_second_residue period_above_order
lag_two_periods pivot_zero pivot_can_cancel pivot_distance scale_distance
pivot_unit pivot_two support_to_base excess_density density tail floor room
prefix_density suffix_density overlap_left overlap_right scaled_matches
match_count unscaled_matches identity_overlap scaled_overlap identical_support
exact_match forecast_excess forecast_gain forecast_hits_floor best_period tail_one
floor_one prefix_share""".split()


def insist(b, label):
    if not b:
        raise ArithmeticError(label)


def pack(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def digest(v):
    return sha256(pack(v)).hexdigest()


def archive(path, mb=16):
    dec = zlib.decompressobj()
    raw = dec.decompress(Path(path).read_bytes(), mb*1024**2)
    insist(dec.eof and not dec.unconsumed_tail and not dec.unused_data, "archive length")
    obj = json.loads(raw)
    insist(pack(obj) == raw, "noncanonical payload")
    return obj


@lru_cache(None)
def alphabet(p):
    return tuple(a for a in range(1,p) if
                 all((h*a)%p not in (0,1,2,p-1,p-2) for h in (1,2)))


@lru_cache(None)
def bases(cap):
    return tuple(j for j in range(3,cap+1)
                 if j == 4 or all(j%i for i in range(2,isqrt(j)+1)))


def teaching(kind, setting, depth):
    """Construct columns by pushing weights from the previous layer."""
    v = setting
    out = [[1]]
    for level in range(1, depth+1):
        if kind == "square":
            out.append([comb(level,j)**2 for j in range(level+1)])
            continue
        dest = [0]*(level+1)
        for j, old in enumerate(out[-1]):
            same, down = {
                "translation": (v,0),
                "composition": (v*int(j>0),0),
                "walk": (v,1),
                "return": (v,j),
                "bessel": (2*j+v,j*j),
                "partitions": (j+v,0),
                "product": (level+v-1,0),
                "alternating": (v+(level&1),0),
                "coupled": (1+(level+j*v)%5,(level+j-1)%3),
                "varying": ((level*(level+1)+v*j)%7,(v+2*(j-1)*level)%5),
            }[kind]
            dest[j+1] += old
            dest[j] += same*old
            if j:
                dest[j-1] += down*old
        out.append(dest)
    return out


def sequence():
    used = set()
    for block, names in enumerate(FAMILIES):
        for name in names:
            for s in range(1, 2 if name == "square" else 4):
                bank = teaching(name, s, 44)
                for n in range(7,45):
                    terminal = tuple(bank[n])
                    if terminal in used:
                        continue
                    used.add(terminal)
                    yield block, name, s, n, bank[:n+1]


def fields(vals, price, p, t):
    """Independent feature map. Rounding uses nearest integer, ties upward."""
    n = len(vals)-1
    gap = n-t
    pivot = vals[t]
    # Find the scale that erases the unknown row's unit diagonal.
    u = next((k for k in range(1,p) if (pivot*k+1)%p == 0),0)
    hit = u in alphabet(p)
    a = {j for j in range(t+1) if vals[j]}
    b = {j for j in range(t+1) if vals[j+gap]}
    both = len(a&b)
    match = sum((u*vals[j]+vals[j+gap])%p == 0 for j in a&b)
    equal = sum(vals[j] == vals[j+gap] for j in a&b)
    after = sum(bool(v) for v in vals[t+1:])
    limit = after+int(not hit)
    nnz = len(a)+after
    predict = after+len(a|b)-match
    def ratio(k, d):
        q, r = divmod(256*k, d)
        return q+int(2*r >= d)
    def bits(*args):
        return [256*int(x) for x in args]
    features = [ratio(t,n), ratio(gap,n), ratio(p,n), ratio(min(p,3*gap),gap)]
    features += bits(not gap%p, not t%p, not n%p, gap==p, gap==1, t==0, t==1, gap+1==p,
                     gap-1==p, not (n+1)%p, not (t-1)%p, p>n, gap==2*p, not pivot, hit)
    features += [ratio(min(pivot, p-pivot),p), ratio(min(u,p-u),p)]
    features += bits(pivot in (1,p-1), pivot in (2,p-2))
    features += [ratio(nnz,price), ratio(nnz-price,n), ratio(nnz,n+1), ratio(after,price),
                 ratio(limit,price), 256*(price-limit), ratio(len(a),t+1), ratio(len(b),t+1),
                 ratio(both,len(a)+1), ratio(both,len(b)+1), ratio(match,both+1),
                 256*match, ratio(equal,both+1)]
    features += bits(equal==both, match==both and hit, a==b, a==b and match==len(a))
    features += [ratio(predict-price,price)]
    features += bits(hit and predict<price, hit and predict==limit, nnz==price, after==1, limit==1)
    features += [ratio(len(a),nnz)]
    insist(len(features)==len(NAMES), "bad feature count")
    return tuple(features), limit


def possible(last, cap=59):
    n = len(last)-1
    mods = bases(cap)
    row = {p: tuple(v%p for v in last) for p in mods}
    base, m = min((sum(v>0 for v in a), p) for p,a in row.items())
    decisions = []
    for p in mods:
        if p == 4 or not alphabet(p):
            continue
        a = row[p]
        # Positions below the base-th nonzero from the right cannot win.
        nonzero = [j for j,v in enumerate(a) if v]
        boundary = nonzero[-base]
        for j in range(n-1, boundary-1, -1):
            f, low = fields(a,base,p,j)
            if low<base:
                decisions.append((p,j,f,low))
    return base, m, row, decisions


def choice(p, last, earlier):
    """Enumerate every allowed scale directly on integer rows."""
    e = [v%p for v in earlier]
    terms = [(x,y) for x,y in zip(last, e) if x]
    fixed = sum(v!=0 for v in last[len(e):])+sum(bool(y) and not x for x,y in zip(last,e))
    # No inverse or cancellation histogram is used for verification.
    return min((fixed+sum((u*x+y)%p != 0 for x,y in terms), u) for u in alphabet(p))


def linear(model, f):
    return sum(v*w for v,w in zip(f,model["weights"],strict=True))


def learned_model(data):
    model_file = Path("model/response.json")
    final = data["policies"]["final"]
    insist(pack(final)==model_file.read_bytes(), "model file")
    for name, spec in data["policies"].items():
        if name == "neural":
            insist(spec["hidden"]==8 and len(spec["weights"])==8*(len(NAMES)+2), "comparator")
        else:
            insist(spec["features"]==NAMES and len(spec["weights"])==len(NAMES), name)
        insist(spec["scale"]==10000 and all(type(x) is int for x in spec["weights"]), name)
    insist(data["policies"]["initial"]["weights"]==[0]*len(NAMES), "prior")
    for state, trace in zip(("counts","paths","final"),data["updates"],strict=True):
        insist(len(trace)==120 and trace[-1][1]==data["policies"][state]["weights"], state)
        insist(all(type(loss) is int and len(vector)==len(NAMES) and
                   all(type(x) is int for x in vector) for loss, vector in trace), "trace")


def check_training():
    data = archive("results/response/training.zlib")
    learned_model(data)
    summary = [Counter() for _ in FAMILIES]
    observations = 0
    for record, case in zip(data["episodes"], sequence(), strict=True):
        stage, family, parameter, n, rows = case
        meta = [stage,family,parameter,n,digest(rows[-1])]
        insist(record[:5]==meta,"curriculum")
        model = data["policies"][("initial","counts","paths")[stage]]
        base,m,grid,actions = possible(rows[-1])
        observed = []
        by_time = defaultdict(list)
        score = []
        for p,t,f,bound in actions:
            value, scale = choice(p, grid[p], rows[t])
            insist(value>=bound, "lower bound")
            by_time[t].append((value,p,scale))
            observed.append(max(0,base-value))
            score.append((-linear(model,f),p,-t))
        seq = list(dict.fromkeys(-t for a,b,t in sorted(score)))
        log = []
        cost = base
        for t in seq:
            u,p,a = min(by_time[t])
            cost = min(u,cost)
            log.append([t,u,p,a,cost])
        insist(record[5]==[base,m,log,digest(observed)], (family,parameter,n))
        first = log[0][-1] if log else base
        summary[stage].update(episodes=1,purchases=len(log),base=base,first=first,
                              improvable=int(cost<base),available=base-cost)
        observations += len(actions)
    insist(summary==data["summary"], "training totals")
    print("Independently reconstructed",len(data["episodes"]),"episodes and", observations,
          "period and time pairs")
    for s in summary:
        print(dict(s))
    print("All initial, intermediate and final policies bound to the archive")


if __name__ == "__main__":
    check_training()
