"""A one-step solver for the private-symbol problem in docs/quiet-game.md.

Only the masses are fitted. The 75 envelopes, private comparisons and
candidate library are constructed from the specification. No decision tree,
training case, test case or solver table is consulted during a search.
"""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from types import MappingProxyType
import json

from algofoundry.quiet_game import Decision
from algofoundry.quiet_rank import PROGRAMS, as_rule, dot, first
from algofoundry.routed import require

MODEL = Path("model/quiet-balance.json")
EXPECTED = "4664f843cbda686c23fd2c19d7cd57409f0790bed2ace410c3ca5f25ce845bbc"
IDS = tuple(j for j, (a, b, c, d, e, f) in enumerate(PROGRAMS)
            if a > max(b, d, f) and c > max(b, d) and e > b)
ACTIONS = tuple(PROGRAMS[j] for j in IDS)
FULL = (1 << len(IDS)) - 1
COMPATIBLE = ((0, 1), (0, 3), (0, 5), (2, 1), (2, 3), (4, 1))


def bits(mask):
    while mask:
        j = first(mask)
        yield j
        mask ^= 1 << j


@dataclass(frozen=True)
class Problem:
    menu: tuple
    replies: tuple
    support: object
    initial: int


@lru_cache(maxsize=1)
def problem():
    """Build from scratch, keeping one simplest representative per maximal set."""
    def minus(x, y):
        return tuple(u-v for u, v in zip(x, y, strict=True))

    @lru_cache(None)
    def passes(d):
        return sum(1 << j for j, w in enumerate(ACTIONS) if dot(w, d) > 0)

    units = [tuple(int(i == j) for j in range(6)) for i in range(6)]
    viable = {}
    for x in product((0, 1), repeat=6):
        if not any(x) or (x[0] and any(x[1::2])):
            continue
        m = FULL
        for i, j in COMPATIBLE:
            if x[i]:
                m &= passes(minus(x, units[j]))
            if x[j]:
                m &= passes(minus(units[i], x))
        if m:
            viable[x] = m
    possible = [set() for _ in ACTIONS]
    for x, y in product(viable, repeat=2):
        if y[0] or (x[1] and y[2]) or not any(x[i] and y[j] for i, j in COMPATIBLE):
            continue
        d = minus(x, y)
        for k in bits(viable[x] & viable[y] & passes(d)):
            possible[k].add(d)
    retained = []
    for i in sorted(range(len(IDS)), key=lambda i: -len(possible[i])):
        if all(not possible[i] <= possible[j] for j in retained):
            retained.append(i)
    retained.sort()
    sets = [possible[i] for i in retained]
    support = {d: sum(1 << i for i, group in enumerate(sets) if d in group)
               for d in sorted(set().union(*sets))}
    require((len(IDS), len(sets), len(support)) == (644, 75, 197), "wrong problem dimensions")
    replies = tuple((mask, passes(d), d) for d, mask in support.items() if passes(d) != FULL)
    passes.cache_clear()
    return Problem(tuple(IDS[i] for i in retained), replies, MappingProxyType(support),
                   (1 << len(sets)) - 1)


@dataclass(frozen=True)
class Prior:
    """Integer masses. At the base distribution each envelope has two votes."""
    mass: tuple

    def __post_init__(self):
        require(type(self.mass) is tuple and len(self.mass) == 75 and
                all(type(m) is int and m > 0 for m in self.mass), "invalid prior")
        # Use differences from a common mass to keep the update sparse.
        base = min(set(self.mass), key=lambda m: (-self.mass.count(m), m))
        object.__setattr__(self, "_base", base)
        object.__setattr__(self, "_delta", tuple(
            (1 << j, m-base) for j, m in enumerate(self.mass) if m != base))

    def weight(self, mask):
        return self._base * mask.bit_count() + sum(x for bit, x in self._delta if bit & mask)

    def choose(self, state):
        """Minimize worst surviving mass. Return program ID and unnormalized risk."""
        game = problem()
        require(type(state) is int and 0 < state <= game.initial, "invalid state")
        levels = {}
        for carrier, yes, _ in game.replies:
            child = state & carrier
            if child:
                value = self.weight(child)
                levels[value] = levels.get(value, FULL) & yes
        candidates = FULL
        for value in sorted(levels, reverse=True):
            narrower = candidates & levels[value]
            if not narrower:
                return IDS[first(candidates)], value
            candidates = narrower
        return IDS[first(candidates)], 0

    def search(self, verify):
        """Submit one vector at a time. No paid call is hidden in the policy.

        The verifier must be truthful, on a single fixed solvable instrument
        with at least four events and the required private symbols. An empty
        state proves infeasibility in this library. Each positive prior gives
        a decreasing state. The released masses are certified for seven calls.
        """
        game = problem()
        state = game.initial
        history = []
        while state:
            j, _ = self.choose(state)
            w = PROGRAMS[j]
            answer = verify(w)
            if answer is None:
                return Decision(as_rule(w), (*history, (w, None)))
            d = tuple(answer)
            require(len(d) == 6 and all(type(x) is int and -1 <= x <= 1 for x in d)
                    and dot(d, w) <= 0, "invalid reply")
            history.append((w, d))
            child = state & game.support.get(d, 0)
            require(child != state, "no information")
            state = child
        return Decision(None, tuple(history))


def load(path=MODEL):
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest() == EXPECTED, "unexpected balance weights")
    return Prior(tuple(json.loads(raw)))
