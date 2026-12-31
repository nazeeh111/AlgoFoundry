"""Seven paid submissions, at most one more than the chosen reference.

The absolute bound holds with arbitrary truthful rejections. The relative
bound is for feasible instruments with the same fixed verifier order.
See docs/quiet-guard.md. The four compiled decisions are external to the
learned weights. Inference needs neither the compiler nor training inputs.
"""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path
from types import MappingProxyType
import json

from algofoundry.quiet_balance import Prior, load as load_prior, problem
from algofoundry.quiet_game import Decision
from algofoundry.quiet_rank import PROGRAMS, as_rule, dot, first
from algofoundry.routed import require

MODEL = Path("model/quiet-guard.json")
EXPECTED = "d539759f6219b3e28f5436fbb951835d1a09dfdebdf973ffe0447ee3a8e7daf6"
CODES = tuple(product((-1, 0, 1), repeat=6))


@dataclass(frozen=True)
class Guard:
    reference: Prior
    learned: Prior
    trigger: tuple
    alternate: tuple
    repairs: object

    def search(self, verify):
        """Pay for each submission including acceptance. Return the full transcript.

        A shadow follows the reference independently of the real envelope
        set. A reference proposal already known to fail can be informative
        about the order and is charged. The inserted proposal itself is
        never resubmitted.
        """
        game = problem()
        actual = shadow = game.initial
        history = []
        saved = None
        special = False
        while actual:
            n = len(history)
            require(n < 7, "exceeded the verified call budget")
            insert = n == 1 and history[0][1] == self.trigger
            if insert:
                j, _ = self.learned.choose(actual)
            elif special:
                j = self.repairs.get(actual)
                if j is None:
                    j, _ = self.reference.choose(actual)
            elif saved is not None and n == 6:
                require(actual.bit_count() == 1, "uncertain last proposal")
                j = game.menu[first(actual)]
            else:
                j, _ = self.reference.choose(shadow)
                if saved is not None and j == saved[0]:
                    # A known true failure advances the shadow for free.
                    shadow &= game.support[saved[1]]
                    j, _ = self.reference.choose(shadow)
                    require(j != saved[0], "invalid replay")

            w = PROGRAMS[j]
            answer = verify(w)
            if answer is None:
                return Decision(as_rule(w), (*history, (w, None)))
            d = tuple(answer)
            require(len(d) == 6 and all(type(x) is int and -1 <= x <= 1 for x in d)
                    and dot(w, d) <= 0, "invalid reply")
            history.append((w, d))
            actual &= game.support.get(d, 0)
            if insert:
                saved = j, d
                special = d == self.alternate
            elif not special:
                shadow &= game.support.get(d, 0)
        return Decision(None, tuple(history))


def load(reference="uniform", path=MODEL):
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest() == EXPECTED, "unexpected guard")
    require(reference in ("uniform", "late"), "unknown reference")
    config = json.loads(raw)
    prior = load_prior()
    ref = [2]*75
    if reference == "late":
        ref[config["late_gain"]] += 1
        ref[config["late_loss"]] -= 1
    edits = {sum(1 << i for i in ids): j for ids, j in config["repairs"]}
    return Guard(Prior(tuple(ref)), prior, CODES[config["trigger"]],
                 CODES[config["alternate"]], MappingProxyType(edits))
