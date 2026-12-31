"""Learn to rank proposals across environments, subject to a worst-case cap.

See docs/field-trial.md. Only counters for successful programs persist
from training. The planner never reads training tasks or evaluation data.
"""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from math import prod
from pathlib import Path
import json
import zlib

from algofoundry.quiet_balance import IDS, FULL, bits, problem
from algofoundry.quiet_game import Decision
from algofoundry.quiet_rank import PROGRAMS, as_rule, dot
from algofoundry.routed import require

MODEL = Path("model/quiet-field.zlib")
EXPECTED = "9957bd6a7d235a492a95f4cea3120a51301516d8a3123de651ca806eb3f6a1d7"
STAGES = ("plain", "signed", "pair", "field", "latest", "symbolic", "pooled", "permuted")


@dataclass(frozen=True)
class Weights:
    sizes: tuple
    counts: tuple

    def rank(self, stage="field"):
        """Maximize worst empirical hit fraction, then total and earlier hits."""
        require(stage in STAGES, "unknown stage")
        if stage == "plain":
            return tuple(range(len(IDS)))
        old, *later = self.counts
        sizes = self.sizes[1:]
        if stage == "signed":
            return tuple(sorted(range(len(IDS)), key=lambda i: -old[i]))
        if stage == "pair":
            sizes, later = sizes[:2], later[:2]
        if stage == "latest":
            sizes, later = sizes[-1:], later[-1:]
        denominator = prod(sizes)

        def value(i):
            if stage == "permuted":
                i = (i+1) % len(IDS)
            successes = [table[i] for table in later]
            floor = min((denominator//n)*a for n, a in zip(sizes, successes, strict=True))
            if stage == "pooled":
                floor = 0
            return floor, sum(successes), 0 if stage in ("symbolic", "latest") else old[i]

        return tuple(sorted(range(len(IDS)), key=value, reverse=True))


def load(path=MODEL):
    dec = zlib.decompressobj()
    b = dec.decompress(Path(path).read_bytes(), 32000)
    require(dec.eof and not dec.unused_data and not dec.unconsumed_tail and
            sha256(b).hexdigest() == EXPECTED, "wrong field weights")
    obj = json.loads(b)
    return Weights(tuple(obj["sizes"]), tuple(map(tuple, obj["counts"])))


class Planner:
    """Compute shortest worst-case depths before breaking ties with the model.

    The same deterministic subproblems can be shared across controllers.
    No priority, fitted value, test result or direction history enters them.
    """
    def __init__(self):
        game = problem()
        rows = sorted(game.replies, key=lambda t: (-t[0].bit_count(), t[1].bit_count(), t[2]))
        direct = [FULL]*len(game.menu)
        for support, ok, _ in rows:
            for i in bits(support):
                direct[i] &= ok

        @lru_cache(None)
        def allowed(state, cap):
            if cap == 1:
                valid = FULL
                for i in bits(state):
                    valid &= direct[i]
                    if not valid:
                        break
                return valid
            valid = FULL
            for support, ok, _ in rows:
                child = state & support
                if child and valid & ~ok and not allowed(child, cap-1):
                    valid &= ok
                    if not valid:
                        break
            return valid

        @lru_cache(None)
        def shortest(state):
            require(0 < state <= game.initial, "empty state")
            for depth in range(1, 8):
                live = allowed(state, depth)
                if live:
                    return depth, live
            raise ArithmeticError("no winning action")

        self.allowed = allowed
        self.shortest = shortest


@dataclass(frozen=True)
class Policy:
    order: tuple
    planner: Planner

    def search(self, verify):
        game = problem()
        state, bound = game.initial, 8
        history = []
        while state:
            depth, options = self.planner.shortest(state)
            require(depth < bound, "invalid deadline")
            bound = depth
            j = next(i for i in self.order if options >> i & 1)
            w = PROGRAMS[IDS[j]]
            reply = verify(w)
            if reply is None:
                return Decision(as_rule(w), (*history, (w, None)))
            d = tuple(reply)
            require(len(d) == 6 and all(type(x) is int and -1 <= x <= 1 for x in d)
                    and dot(w, d) <= 0, "invalid reply")
            history.append((w, d))
            state &= game.support.get(d, 0)
        return Decision(None, tuple(history))
