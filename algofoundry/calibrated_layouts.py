"""Choose a physical measurement using an integer reduction program.

This is a constructive extension of probe_layouts.Grid. Only the sensor
simulator sees D. The search sees local signed traces, baseline charges
and the paid tile counts. The instrument targets arrays with known
conditional geometry and is not a general sparse-array reader.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import prod

from algofoundry.cancellation import coefficients, score
from algofoundry.probe_layouts import Grid, check

CHANNELS = (3, 5, 7, 11, 13, 17)


def offsets(tapes):
    return tuple((1 if i % 2 else -1) - sum(row)
                 for i, row in enumerate(zip(*tapes, strict=True)))


@lru_cache(maxsize=128)
def positions(channel, n):
    """Choose n odd row indices visible to exactly this channel.

    Channel 1 denotes the correction group. It is invisible to all six.
    """
    rows = []
    b = channel
    while len(rows) < n:
        if all(b % v for v in CHANNELS if v != channel):
            rows.append(b)
        b += 2*channel
    return tuple(rows)


@dataclass(frozen=True)
class Instrument:
    d: int
    m: int
    tapes: tuple
    R: int
    L: int
    V: int
    pos: tuple

    @classmethod
    def make(cls, d, m, taps):
        grid = Grid(d, m)
        traces = tuple(tuple(z) for z in taps)
        check(len(traces) == len(CHANNELS) and all(
            len(v) == grid.k+1 and all(type(x) is int for x in v) for v in traces),
              "incompatible local traces")
        result = []
        R = 1
        for v, t in zip(CHANNELS+(1,), traces+(offsets(traces),), strict=True):
            plus = max(0, max(t))
            minus = max(0, -min(t))
            rows = positions(v, plus+minus)
            if rows:
                R = max(R, rows[-1])
            result.append(plus)
        # The two long arms make any non-unit payload width unaffordable.
        q = 1 << (64*(R+1)*(R+d+2)-1).bit_length()
        L = q//2
        V = q + 2*R*m - L - 2*R*(R+1) - 4*R*d - sum(result) + R+1
        check(L > 4*(R+d)+2 and V > R+2, "short arm")
        return cls(d, m, traces, R, L, V, tuple(result))

    @property
    def capacity(self):
        return self.L << (self.d+1)

    @property
    def target(self):
        return self.L << (self.m+1)

    def baseline(self, j, channel):
        """Known count of the array before signed changes."""
        if channel == 1:
            pos = sum(self.pos)
        else:
            pos = self.pos[CHANNELS.index(channel)]
        t = self.d-j
        l = self.R//channel
        total = self.L + (4*(self.R+1+self.d)-2*t)*l - 2*channel*l*(l+1)
        return ((total + pos + (self.V-1)//channel - l) << t)+1


def priority(rule, n, tapes):
    """Prefer the largest predicted absolute count difference."""
    w = coefficients(rule, n, 1, 1)
    return tuple(sorted(CHANNELS, key=lambda v:
                 -abs(score(w, tapes[CHANNELS.index(v)][:n+1]) or 0)))


def pooled(instrument, order, query, calibrate=None, log=None):
    """Infer the cheapest grid with or without paid calibration.

    No true mask or oracle formula is accessible here. Only the supplied
    count callbacks receive physical queries. The caller may also pass
    an order with its own private, per-instance state. No state survives
    between searches in the reference experiment.
    """
    ins = instrument
    if log is None:
        log = []
    check(not log, "supply an empty bill")
    k = ins.d - ins.m
    sensors = {}
    probes = []
    known = 0

    def intersects(block):
        j = block.bit_count()
        if not block or j > k:
            return bool(block)
        n = k-j
        if j not in sensors:
            if not n:
                sensors[j] = (1, -1)
            else:
                choices = tuple(order(n, ins.tapes, tuple(probes)))
                check(sorted(choices) == list(CHANNELS), "invalid proposal")
                for v in choices:
                    if calibrate is None:
                        sensors[j] = v, None
                        break
                    h = calibrate(j, v)
                    log.append(("control", j, v, h))
                    change = h-ins.baseline(j, v)
                    probes.append((n, v, change))
                    if change:
                        sensors[j] = v, change
                        break
            check(j in sensors, "no responsive instrument")
        v, active = sensors[j]
        h = query(block, v)
        log.append(("target", block, v, h))
        change = h-ins.baseline(j, v)
        if active is not None:
            check(change in (0, active), "sensor contradicts calibration")
        return change == 0

    width = (ins.d+ins.m-1)//ins.m
    for start in range(0, ins.d, width):
        pool = ((1 << min(width, ins.d-start))-1) << start
        while known.bit_count() < ins.m and intersects(pool):
            block = pool
            while block.bit_count() > 1:
                left, right = 0, block
                for _ in range(block.bit_count()//2):
                    left |= right & -right
                    right &= right-1
                block = left if intersects(left) else right
            known |= block
            pool ^= block
    check(known.bit_count() == ins.m, "measurement schedule incomplete")
    A = ((1 << ins.d)-1) ^ known
    h = query(A, 1)
    log.append(("verify", A, 1, h))
    success = h == ins.target
    check(h in (ins.target, ins.target+1), "impossible final price")
    if not success:
        check(calibrate is None, "calibrated search failed")
        # For k-1 doubled axes the price is independent of the marked set.
        A = (1 << (k-1))-1
        h = ins.baseline(k-1, 1)
    sides = tuple(1+((A >> i) & 1) for i in range(ins.d))+(1, 1)
    check(h*prod(sides) <= ins.capacity, "layout over budget")
    return sides, h, success
