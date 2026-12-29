"""Single recorded comparison of calibration searches on new instrument families."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import process_time_ns
import json
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from algofoundry.boundary_signal import row as wall
from bench.response_methods import METHODS, preparation, trial
from tools.response_lock import (ROOT, JOURNAL, attempt, canonical, digest, history, require, verify_events)

FAMILIES = ("series","nodes","layers","mixture")
RECORD = ROOT/"panel.zlib"
CLOCK = ROOT/"times.json"


def parameters(seed, family, i, nonce):
    """Parameter draw. Rejections depend on input identities only."""
    text = f"{seed}/{family}/{i:02d}/{nonce}/"
    def pick(slot, upto):
        return 1+int.from_bytes(sha256((text+str(slot)).encode()).digest(),"big")%upto
    if family == "series":
        return [pick(0,11),pick(1,11),pick(2,11)]
    if family == "nodes":
        return [pick(0,19),pick(1,17)]
    if family == "layers":
        a = pick(0,7)
        b = 1+(a+pick(1,6)-1)%7
        return [a,b,pick(2,7),pick(3,7)]
    options = list(range(1,14))
    return [options.pop(pick(j,len(options))-1) for j in range(3)]


def instrument(family, values, n):
    """Triangular arrays. The policy is told only the terminal row."""
    if family == "series":
        # Column j is x^j/(1-c*x) times ((1+a*x)/(1-b*x))^j.
        a,b,c = values
        columns = [[c**r for r in range(n+1)]]
        for j in range(1,n+1):
            prev = columns[-1]
            cur = [1]
            for r in range(1,n-j+1):
                cur.append(prev[r]+a*prev[r-1]+b*cur[-1])
            columns.append(cur)
        return [[columns[j][t-j] for j in range(t+1)] for t in range(n+1)]
    if family == "mixture":
        # Signed sum of three translation operators on monomials.
        a,b,c = values
        total = [[0]*(t+1) for t in range(n+1)]
        for shift, sign in ((a,1),(b,1),(c,-1)):
            v = [1]
            for t in range(n+1):
                for j,x in enumerate(v):
                    total[t][j] += sign*x
                v = [shift*x+y for x,y in zip(v+[0],[0]+v)]
        return total
    rows = [[1]]
    for r in range(1,n+1):
        old = rows[-1]+[0,0,0]
        if family == "nodes":
            a,b = values
            values_r = [old[j-1]+(j*(j+a)+b)*old[j] for j in range(r+1)]
        else:
            require(family=="layers","unknown generator")
            a,b,c,d = values
            values_r = [old[j-1]+(a if j%2==0 else b)*old[j]+
                        (d if j%2==0 else c)*old[j+1] for j in range(r+1)]
        rows.append(values_r)
    return rows


def cases(seed):
    # All fitting and development orders were <=44 except this exposed stencil.
    seen = {digest(wall(n)) for n in range(45,77)}
    for family in FAMILIES:
        for index in range(64):
            order = 45+index//2
            for nonce in range(1000):
                params = parameters(seed,family,index,nonce)
                rows = instrument(family,params,order)
                terminal = digest(rows[-1])
                if terminal not in seen:
                    seen.add(terminal)
                    break
            else:
                raise ValueError("no fresh input")
            spec = [f"{family}-{index:02d}",order,params,nonce,terminal,digest(rows)]
            yield spec, rows


def evaluate(seed, emit=None):
    trained = preparation()
    records = []
    timings = Counter()
    for spec, rows in cases(seed):
        if emit:
            emit(["input",spec[0],digest(spec)])
        result = [trial(rows,cap,trained,timings) for cap in ([59,97] if spec[1]>60 else [59])]
        records.append([spec,result])
        if emit:
            emit(["result",spec[0],digest(result)])
        if len(records)%32==0:
            print("completed",len(records),flush=True)
    return records,dict(timings)


def existing(seed):
    """No replay until a complete first attempt and its records are present."""
    compressed = RECORD.read_bytes()
    dec = zlib.decompressobj()
    payload = dec.decompress(compressed, 32*1024**2)
    require(dec.eof and not dec.unused_data and not dec.unconsumed_tail, "invalid panel")
    records = json.loads(payload)
    require(len(records)==256 and canonical(records)==payload, "unexpected coverage")
    verify_events(seed,records,JOURNAL)
    times = json.loads(CLOCK.read_bytes())
    require(times["archive"]==sha256(payload).hexdigest() and
            set(times["policies"])==set(METHODS)|{"preparation"}
            and all(type(v) is int and v>0 for v in times["policies"].values())
            and sum(times["policies"].values())<times["process_ns"],"invalid timings")
    return payload


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args = p.parse_args()
    seed = history(creating=args.record)
    start = process_time_ns()
    if args.record:
        with attempt(seed) as emit:
            records,times = evaluate(seed,emit)
            data = canonical(records)
            duration = process_time_ns()-start
            meta = dict(archive=sha256(data).hexdigest(),policies=times,process_ns=duration)
            with RECORD.open("xb") as f:
                f.write(zlib.compress(data,9))
            with CLOCK.open("xb") as f:
                f.write(canonical(meta))
    else:
        existing(seed)
        records,_ = evaluate(seed)
        data = canonical(records)
    require(existing(seed)==data,"changed decisions")
    print("calls checked",len(records),"uncompressed bytes",len(data),"elapsed CPU ns",process_time_ns()-start)


if __name__ == "__main__":
    main()
