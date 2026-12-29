"""A compiled learner for signed triples with the five learned features fixed.

The immutable tables are built once. A stream's only persistent state is
one integer, initially zero. The program has no access to earlier examples.
Its contract is exact equivalence to a specific deterministic replay fit.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.routed import SUBSETS, additive, conflict, require, signatures


def direction(x, y):
    """A base-three code in the same order as the five feature differences."""
    code = 0
    for j in range(5):
        code = 3*code + 1 + ((x >> j) & 1) - ((y >> j) & 1)
    return code


def task_codes(values):
    """Reduce a solvable signed task to just the distinctions used by the model."""
    triple = tuple(values)
    require(len(triple) == 3 and all(type(x) is int and x > 0 for x in triple),
            "need three positive integer magnitudes")
    book = additive([{-v, v} for v in triple])
    require(conflict(book) is None, "ambiguous signed task")
    labels = signatures(book)
    return tuple(sorted({direction(labels[x], labels[y])
                         for i in (1,3,5,7) for j in (0,2,4,6) if not i & j
                         for x in book[i] for y in book[j]}))


@dataclass(frozen=True)
class Replay:
    """Output kinds are weights, preference (-1, 0, +1), or student success (0, 1)."""
    kind: str
    alphabet: tuple
    outputs: tuple
    transitions: tuple

    def column(self, magnitudes):
        return self.alphabet.index(task_codes(magnitudes))

    def validate(self, state):
        require(type(state) is int and 0 <= state < len(self.outputs), "invalid state")

    def advance(self, state, magnitudes):
        """Pure update. A rejected task never changes the caller's state."""
        self.validate(state)
        return self.transitions[state][self.column(magnitudes)]

    def observe(self, state):
        self.validate(state)
        return self.outputs[state]

    def policy(self, state):
        """Export a score in the ordinary decoder format, with no history attached."""
        require(self.kind == "weights", "only the full transducer reports weights")
        return dict(mask=31, subsets=list(SUBSETS), weights=list(self.observe(state)) + [0]*3)

    def split(self, state):
        """Represent a state by its literal weights and a local integer below ten."""
        require(self.kind == "weights", "literal weight mode required")
        w = self.observe(state)
        return w, self.outputs[:state].count(w)

    def join(self, weights, extra):
        require(self.kind == "weights", "literal weight mode required")
        w = tuple(weights)
        require(len(w) == 5 and all(type(c) is int for c in w), "need five integers")
        indices = [i for i, row in enumerate(self.outputs) if row == w]
        require(type(extra) is int and 0 <= extra < len(indices), "invalid weight state")
        return indices[extra]


def load(kind="weights", path="model/routed-replay.json"):
    """Accept only the released model bytes. The independent verifier derives them."""
    data = Path(path).read_bytes()
    require(sha256(data).hexdigest() == "d6dc27c57998f43247b0896f56770f5ddd6fce6166a7c4ca2ea7cc20a7886ed6", "wrong replay model")
    trained = json.loads(data)
    require(kind in trained["machines"], "unknown replay output")
    machine = trained["machines"][kind]
    labels = tuple(tuple(w) if kind == "weights" else w for w in machine["outputs"])
    return Replay(kind, tuple(map(tuple, trained["alphabet"])), labels,
                  tuple(map(tuple, machine["transitions"])))


if __name__ == "__main__":
    learner = load()
    for first in ((2,4,1), (2,4,3)):
        start = learner.advance(0, first)
        end = learner.advance(start, (2,3,4))
        a, _, c, _, e = learner.observe(end)
        print(first, "initial weights and memory", learner.split(start),
              "then (2, 3, 4)", learner.observe(end), "advice margin", c+e-a)
