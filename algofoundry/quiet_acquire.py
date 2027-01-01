"""Recover every program label through the same one-failure verifier.

In training only, further submissions are permitted after acceptance.
An accepted program restricts the possible replies on every subsequent
query. A failure eliminates entire classes of programs. See docs/acquire.md.
"""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from types import MappingProxyType
import json
import zlib

from algofoundry.quiet_balance import ACTIONS, COMPATIBLE, FULL, IDS, bits
from algofoundry.quiet_guard import CODES
from algofoundry.quiet_rank import PROGRAMS, dot
from algofoundry.routed import require

CAP = 16
PATH = Path("model/quiet-acquire.zlib")
EXPECTED = "3f62c12242fe51530810967244f6aa2bc188942a08ec936f82544f982b37249b"
CODE = {d: i for i, d in enumerate(CODES)}


@dataclass(frozen=True, eq=False)
class System:
    reps: tuple
    classes: tuple
    possible: tuple
    failures: tuple
    support: tuple
    yes: tuple
    all_rows: int
    all_replies: int

    def expand(self, rows):
        return sum(self.classes[j] for j in bits(rows))

    @lru_cache(maxsize=512)
    def normalize(self, rows, columns):
        """Remove constant positive rows and irrelevant columns to a fixed point."""
        certain = 0
        while rows:
            used = direct = 0
            restriction = columns
            for i in bits(rows):
                failed = self.failures[i] & columns
                if failed:
                    used |= failed
                else:
                    direct |= 1 << i
                    restriction &= self.possible[i]
            if not direct:
                return rows, used, certain
            certain |= direct
            columns = used & restriction
            rows ^= direct
        return 0, 0, certain

    @lru_cache(maxsize=512)
    def negative(self, rows, columns, i):
        """Keep inclusion-maximal children. Smaller ones use a covering state."""
        pool = {rows & self.support[d] for d in bits(columns & self.failures[i])}
        maximal = []
        for s in sorted(pool-{0}, key=lambda m: (-m.bit_count(), m)):
            if all(s & t != s for t in maximal):
                maximal.append(s)
        return tuple(maximal)

    @lru_cache(maxsize=512)
    def default(self, rows, columns):
        """Cache grammar calculations only, independently of the training run."""
        return self.priority(rows, columns)[0][2]

    def priority(self, rows, columns):
        """Rank by the larger residual count of distinct failure patterns.

        For a negative answer count patterns represented among survivors.
        For a positive one restrict patterns to the new possible columns.
        Counts need only be upper bounds, as the planner verifies depth.
        """
        groups = {}
        for i in bits(rows):
            pattern = columns & self.failures[i]
            groups[pattern] = groups.get(pattern, 0) | (1 << i)
        levels = {}
        singles = sum(x for x in groups.values() if x.bit_count() == 1)
        others = [x for x in groups.values() if x.bit_count() != 1]
        for d in bits(columns):
            n = (singles & self.support[d]).bit_count()
            n += sum(bool(x & self.support[d]) for x in others)
            levels[n] = levels.get(n, self.all_rows) & self.yes[d]
        keys = []
        for i in bits(rows):
            negative = max((n for n, ok in levels.items() if not ok >> i & 1), default=0)
            positive = len({pattern & self.possible[i] for pattern in groups}-{0})
            keys.append((max(negative, positive), negative+positive, i))
        return sorted(keys)


@lru_cache(1)
def system():
    """Retain every distinct envelope, including nonmaximal ones."""
    def sub(a, b):
        return tuple(x-y for x, y in zip(a, b, strict=True))

    @lru_cache(None)
    def passed(d):
        return sum(1 << j for j, w in enumerate(ACTIONS) if dot(w, d) > 0)

    units = [tuple(int(i == j) for j in range(6)) for i in range(6)]
    profiles = {}
    for x in product((0, 1), repeat=6):
        if not any(x) or x[0] and any(x[1::2]):
            continue
        compatible = FULL
        for i, j in COMPATIBLE:
            if x[i]:
                compatible &= passed(sub(x, units[j]))
            if x[j]:
                compatible &= passed(sub(units[i], x))
        if compatible:
            profiles[x] = compatible
    cases = [0]*len(IDS)
    for x, y in product(profiles, repeat=2):
        if y[0] or x[1] and y[2] or not any(x[a] and y[b] for a, b in COMPATIBLE):
            continue
        d = sub(x, y)
        for i in bits(profiles[x] & profiles[y] & passed(d)):
            cases[i] |= 1 << CODE[d]
    group = {}
    for i, subset in enumerate(cases):
        group[subset] = group.get(subset, 0) | (1 << i)
    envelopes = tuple(group)
    names = tuple(IDS[min(bits(m))] for m in group.values())
    every = (1 << len(names))-1
    supports, ok, failures = [0]*729, [0]*729, [0]*len(names)
    union = 0
    for i, p in enumerate(envelopes):
        union |= p
        for d in bits(p):
            supports[d] |= 1 << i
    for d in bits(union):
        for i, j in enumerate(names):
            if dot(PROGRAMS[j], CODES[d]) > 0:
                ok[d] |= 1 << i
            else:
                failures[i] |= 1 << d
    require((len(names), union.bit_count()) == (347, 197) and all(failures), "wrong geometry")
    passed.cache_clear()
    return System(names, tuple(group.values()), envelopes, tuple(failures),
                  tuple(supports), tuple(ok), every, union)


@dataclass(frozen=True)
class Labels:
    positives: int
    history: tuple

    def identifiers(self):
        return tuple(IDS[i] for i in bits(self.positives))


@dataclass(frozen=True)
class Collector:
    edits: object

    def recover(self, verify):
        """Return a 644-bit label mask and a complete, paid experiment trace.

        The instrument is fixed, solvable, private-symbol, with n>=4. A
        callback must give acceptance or one true failed difference. It can
        return different truthful failures when the query order changes.
        """
        game = system()
        rows, columns = game.all_rows, game.all_replies
        accepted, trace = 0, []
        while True:
            rows, columns, certain = game.normalize(rows, columns)
            accepted |= certain
            if not rows:
                return Labels(game.expand(accepted), tuple(trace))
            budget = CAP-len(trace)
            require(budget > 0, "acquisition budget exceeded")
            i = self.edits.get((rows, columns, budget))
            if i is None:
                i = game.default(rows, columns)
            require(rows >> i & 1, "not a live query")
            w = PROGRAMS[game.reps[i]]
            answer = verify(w)
            if answer is None:
                trace.append((w, None))
                columns &= game.possible[i]
                continue
            d = tuple(answer)
            require(len(d) == 6 and all(type(x) is int and -1 <= x <= 1 for x in d)
                    and dot(w, d) <= 0, "invalid rejection")
            trace.append((w, d))
            child = rows & game.support[CODE[d]]
            if not child:
                return Labels(game.expand(accepted), tuple(trace))
            # Simulate a larger child that contains every possible winner.
            # No further information is obtained for free from the oracle.
            rows = next(t for t in game.negative(rows, columns, i) if child & t == child)


def load(path=PATH):
    reader = zlib.decompressobj()
    b = reader.decompress(Path(path).read_bytes(), 90000)
    require(reader.eof and not reader.unused_data and not reader.unconsumed_tail
            and sha256(b).hexdigest() == EXPECTED, "unexpected acquisition policy")
    policy = {(int(t, 16), int(u, 16), b): i for t, u, b, i in json.loads(b)}
    return Collector(MappingProxyType(policy))
