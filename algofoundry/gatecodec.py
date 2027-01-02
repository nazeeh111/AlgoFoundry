"""Synthesize and decode exact, randomly accessible programs on 16-bit words.

The fitting unit is a 64-entry tile. A proposal names a nonlinear offset.
The verifier supplies the best integer slope and a pair of obstructions.
A program is valid only after byte accounting and full-domain equivalence.
"""
from dataclasses import dataclass
from functools import lru_cache
from struct import pack, unpack_from

N = 64
MASK = 65535
LOW, HIGH = -32768, 32767
ZERO = (0, 0)
IDENTITY = tuple(range(N))


def ensure(ok, reason):
    if not ok:
        raise ArithmeticError(reason)


def atom(k, a):
    """Encode an integer quadratic, cubic or one-kink term."""
    u = abs(a)
    if u > 256 and k >= 2:
        ensure(u % 16 == 0, "inexact large step")
        u = 256+(u-256)//16
    ensure(0 <= k <= 17 and u <= 1023 and (k != 17 or 1 <= u <= 62), "atom out of range")
    return k+32*((u if a >= 0 else -u) % 2048)


def unpack(code):
    k = code % 32
    a = (code >> 5) - (2048 if code >= 32768 else 0)
    if k >= 2 and abs(a) > 256:
        a = (1 if a > 0 else -1)*(256+16*(abs(a)-256))
    return k, a


@lru_cache(2048)
def table(code):
    k, a = unpack(code)
    if k == 0:
        return tuple(a*t*(63-t)//128 for t in IDENTITY)
    if k == 1:
        return tuple(a*t*(63-t)*(2*t-63)//4096 for t in IDENTITY)
    if k == 17:
        # A signed pulse, used only to exhibit the general query lower bound.
        sign = 1 if a > 0 else -1
        return tuple(64-sign*(129 if t == abs(a) else 0 if t in (0, 63) else 64)
                     for t in IDENTITY)
    return tuple(a*max(0, t-4*(k-1)) for t in IDENTITY)


@lru_cache(4096)
def shape(pair):
    a, b = map(table, pair)
    return tuple(x+y for x, y in zip(a, b, strict=True))


def atoms():
    """Seed expressions for program construction. Coefficients use 1/64 code units."""
    yield 0
    for k in (0, 1):
        for sign in (1, -1):
            for a in (*range(1, 65), 80, 96, 112, 128, 192, 256, 384, 512):
                yield atom(k, sign*a)
    for k in range(2, 17):
        for sign in (1, -1):
            for a in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96,
                      128, 192, 256, 384, 512, 768, 1024, 2048, 4096, 8192):
                yield atom(k, sign*a)


@dataclass(frozen=True)
class Fit:
    width: int
    phase: int
    slope: int
    pairs: tuple


def fit(y, h):
    """Exact integer minimax fit by monotone subgradient search.

    Left of the first nonnegative subgradient the active pair
    has negative slope. To its right one active pair has
    nonnegative slope. Both witnesses are kept for reuse.
    """
    z = [64*a-b for a, b in zip(y, h, strict=True)]
    ensure(len(z) == N, "short tile")
    left, right = LOW, HIGH+1
    below, above = None, None
    while left < right:
        b = (left+right)//2
        d = [w-b*i for i, w in enumerate(z)]
        top, bottom = max(d), min(d)
        i, j = d.index(top), d.index(bottom)
        probe = (top-bottom, b, bottom+63, (i, j))
        if i > j:
            left, below = b+1, probe
        else:
            right, above = b, probe
    witnesses = [p for p in (below, above) if p is not None]
    spread, slope, a, _ = min(witnesses)
    width = (spread//64).bit_length()
    obstruction = tuple(p[3] for p in witnesses)
    # If both endpoints are tied at the same extreme, the opposite
    # extreme and those endpoints already certify this exact spread.
    base = a-63
    if spread and z[0] == z[-1]-63*slope and z[0] in (base, base+spread):
        opposite = base+spread if z[0] == base else base
        t = next(i for i in IDENTITY if z[i]-i*slope == opposite)
        obstruction = ((0, t), (t, 63))
    return Fit(width, a % (1 << 22), slope, obstruction)


def possible(y, h, pairs, width):
    """One-sided test. False certifies that even the best slope cannot fit."""
    if width < 0:
        return False
    low, high = LOW, HIGH
    cap = (64 << width)-1
    for i, j in pairs:
        # abs((64*y[i]-h[i]) - (64*y[j]-h[j]) - b*(i-j)) <= cap.
        if i == j:
            continue
        if i < j:
            i, j = j, i
        delta = 64*(y[i]-y[j])+h[j]-h[i]
        low = max(low, -((cap-delta)//(i-j)))
        high = min(high, (cap+delta)//(i-j))
        if low > high:
            return False
    return True


def residuals(y, h, proposal):
    a, b, w = proposal.phase, proposal.slope, proposal.width
    v = [(y[i]-(a+b*i+h[i])//64) & MASK for i in IDENTITY]
    ensure(all(q < 1 << w for q in v), "incorrect residual width")
    return v


def canonical(y):
    """Erase integer translations and ramps for leakage detection only."""
    a = y[0]
    d = y[1]-a
    return tuple(v-a-d*i for i, v in enumerate(y))


def ramp(y):
    """Exact rational ramp on a block. All representable denominators through 16."""
    delta = y[-1]-y[0]
    for d in range(1, 17):
        a = (delta*d+d-1)//63
        if not LOW <= a <= HIGH or abs(a*63-delta*d) >= d:
            continue
        offsets = [(v-y[0])*d-a*i for i, v in enumerate(y)]
        lo, hi = max(offsets), min(offsets)
        if lo-hi < d:
            return a, d, lo
    return None


@dataclass(frozen=True)
class Segment:
    start: int
    count: int
    repeat: int
    step: int = 0
    divisor: int = 0
    phase: int = 0

    def header(self, y, pointer):
        end = self.start+N*self.count
        if self.divisor:
            tag = 32768+(self.divisor << 8)+self.phase
            return pack("<HHhH", end, y[self.start], self.step, tag)
        return pack("<HHhH", end, pointer, self.step, self.repeat)


def split(y, start=0):
    """Split a bank, charging one descriptor and three dispatch units per segment.

    Literal spans need one header per block. Repeated spans store only the
    first period of blocks. Long affine runs need no tile headers. This
    fixed preliminary objective never reads predicted widths or labels.
    """
    n = len(y)//64
    ensure(n*64 == len(y) and n > 0, "word count must be a multiple of 64")
    rows = [y[i:i+64] for i in range(0, len(y), 64)]
    ramps = [ramp(v) for v in rows]
    keys = [tuple(a-q[0] for a in q) for q in rows]
    values = [0]*(n+1)
    route = [None]*n
    # Suffix runs of translated blocks at five possible periods.
    past, drift = {}, {}
    run = n
    for i in range(n-1, -1, -1):
        x = start+64*i
        alternatives = []

        def option(count, repeat, step=0, d=0, phase=0):
            seg = Segment(x, count, repeat, step, d, phase)
            alternatives.append((4+repeat+values[i+count], -count, repeat, seg))

        if ramps[i] is not None:
            a, d, phase = ramps[i]
            if (i+1 == n or ramps[i+1] != (a, d, (phase+64*a) % d)
                    or rows[i+1][0] != rows[i][0]+(phase+64*a)//d):
                run = i+1
            option(run-i, 0, a, d, phase)
        else:
            run = i

        for period in (1, 2, 4, 8, 16):
            j = i+period
            if j >= n or keys[i] != keys[j]:
                past[period] = 0
                continue
            move = rows[j][0]-rows[i][0]
            if not LOW <= move <= HIGH:
                past[period] = 0
                continue
            extra = past.get(period, 0) if move == drift.get(period) else 0
            past[period], drift[period] = extra+1, move
            option(period+extra+1, period, move)
        # As a literal span can end at any block, maintain its best endpoint.
        if i == n-1 or i+1+values[i+1] < endpoint+values[endpoint]:
            endpoint = i+1
        option(endpoint-i, endpoint-i)
        values[i], _, _, route[i] = min(alternatives, key=lambda q: q[:3])

    out, j = [], 0
    while j < n:
        out.append(route[j])
        j += route[j].count
    return out


def sections(data, fraction):
    inf = 32768-(1 << fraction)
    return split(data[:inf])+split(data[32768:32768+inf], 32768)


def locations(program):
    return [seg.start+64*k for seg in program for k in range(seg.repeat)]


@dataclass(frozen=True)
class Image:
    fraction: int
    index: bytes
    records: bytes
    payload: bytes

    def size(self):
        return len(self.index)+len(self.records)+len(self.payload)

    def evaluate(self, word, library):
        limit = 32768-(1 << self.fraction)
        mag = word & 32767
        if mag >= limit:
            if mag > limit:
                return limit | (1 << (self.fraction-1))
            return 32768 if word & 32768 else limit
        start = word & 32768
        for n in range(0, len(self.index), 8):
            end, base, step, tag = unpack_from("<HHhH", self.index, n)
            if word >= end:
                start = max(end, start)
                continue
            local = word-start
            if tag & 32768:
                return base+(local*step+(tag & 255))//((tag >> 8) & 127)
            a, t = divmod(local, 64)
            reps, key = divmod(a, tag)
            desc = unpack_from("<Q", self.records, (base+key)*8)[0]
            phase = desc & ((1 << 22)-1)
            slope = ((desc >> 22)+32768) % 65536-32768
            h = shape(library[(desc >> 38) & 127])[t]
            width, offset = (desc >> 45) & 31, desc >> 50
            q, bit = divmod(width*t, 8)
            q += 8*offset
            data = int.from_bytes(self.payload[q:q+3], "little")
            delta = (data >> bit) & ((1 << width)-1)
            return ((phase+t*slope+h)//64+delta+reps*step) & MASK
        raise ArithmeticError("uncovered word")


def compile_image(data, fraction, library, plan):
    """Pack a checked image. Each plan entry is (index of expression, Fit)."""
    ensure(1 <= len(library) <= 128 and len(data) == 65536, "encoding bounds")
    index, records, payload = bytearray(), bytearray(), bytearray()
    for segment in sections(data, fraction):
        index.extend(segment.header(data, len(records)//8))
        for pos in locations((segment,)):
            ident, answer = plan[pos]
            ensure(0 <= ident < len(library), "shape index")
            a, b, width = answer.phase, answer.slope, answer.width
            if width > 16:
                ident, a, b, width = 0, 0, 0, 16
                ensure(library[0] == ZERO, "literal needs zero correction")
                bits = data[pos:pos+64]
            else:
                bits = residuals(data[pos:pos+64], shape(library[ident]), answer)
            offset = len(payload)//8
            ensure(offset < 16384, "payload too large")
            record = a | ((b & MASK) << 22) | (ident << 38) | (width << 45) | (offset << 50)
            records.extend(pack("<Q", record))
            packed = sum(q << (width*i) for i, q in enumerate(bits))
            payload.extend(packed.to_bytes(8*width, "little"))
    payload.extend(b"\0\0\0")
    return Image(fraction, bytes(index), bytes(records), bytes(payload))
