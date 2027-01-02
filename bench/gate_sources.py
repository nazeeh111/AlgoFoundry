"""Three transparent training curricula for lossless numeric table synthesis.

The examples are the specified integer tables. Decimal operations specify
their generation and do not certify real transcendental functions.
"""
from decimal import Decimal, localcontext
from hashlib import sha256
from math import isqrt
from struct import pack

from algofoundry.gatecodec import canonical, ensure, split
from bench.bittruth import Format, U, exp_neg

STAGES = ("fixed", "elementary", "components")


def signature(y):
    """Identify translated, tilted, reversed and vertically reflected copies."""
    a, b = canonical(y), canonical(y[::-1])
    return min(a, b, tuple(-x for x in a), tuple(-x for x in b))


def fingerprint(y):
    return sha256(pack("<64i", *signature(y))).digest()


def fixed():
    """Discrete companding, reciprocation and circle coordinates on 16-bit grids."""
    for case in range(3):
        row = []
        for x in range(65536):
            if case == 0:
                v = isqrt(x << 16)
            elif case == 1:
                v = ((1 << 32)-1)//(65536+x)
            else:
                v = isqrt(65535**2-x*x)
            row.append(v)
        yield ("root", "reciprocal", "circle")[case], row


def floating(p, block):
    fmt = Format(p)
    limit = fmt.infinity
    if block == 1:
        names = ("ln", "hypot", "invroot")
    else:
        names = ("exponential", "gaussian", "sigmoid", "tanh")
    data = {k: [] for k in names}
    with localcontext() as c:
        c.prec = 48
        for i in range(limit):
            x = fmt.decode(i)
            enc = fmt.encode
            if block == 1:
                t = Decimal(x)/Decimal(U)
                value = 0 if not i else int(abs(t.ln())*U)
                data["ln"].append(enc(value))
                data["hypot"].append(enc(isqrt(x*x+U*U)))
                data["invroot"].append(enc(isqrt(U**3//x)) if i else limit)
            else:
                e = exp_neg(x)[0]
                data["exponential"].append(enc(e))
                data["gaussian"].append(enc(exp_neg(x*x//(2*U))[0]))
                data["sigmoid"].append(enc(e*U//(U+e)))
                data["tanh"].append(enc(U*(U*U-e*e)//(U*U+e*e)))
    for k, y in data.items():
        ensure(len(y) == limit and max(y) <= limit, "development table bounds")
        yield k+str(p), y


def sources():
    yield STAGES[0], fixed()
    for b in (1, 2):
        yield STAGES[b], (pair for p in (7, 10) for pair in floating(p, b))


def training():
    """Use one vote per affine orbit, irrespective of the number of repetitions."""
    seen, rows, names, ends, log = set(), [], [], [], []
    for stage, stream in sources():
        for name, values in stream:
            run, count = [], 0
            for segment in split(values):
                for k in range(segment.repeat):
                    j = segment.start+64*k
                    y = tuple(values[j:j+64])
                    count += 1
                    s = signature(y)
                    if s not in seen:
                        seen.add(s)
                        run.append(j)
                        names.append([name, j])
                        rows.append(y)
            digest = sha256(pack("<"+"H"*len(values), *values)).hexdigest()
            log.append([stage, name, digest, count, len(run)])
        ends.append(len(rows))
    ensure(len(rows) == len(seen) and ends[0] < ends[1] < ends[2], "curriculum coverage")
    return rows, names, ends, log
