"""Exact comparison trees for the fixed-feature replay learner.

The column tree identifies a signed task for all output modes. The
specialized trees instead return the next full replay state directly.
Both reject ambiguous observations. Comparisons use exact integers.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.routed import require

BASE = 117
EXPECTED = "72835fbbe3ab73fa2194c50b907f28f092eb95ce5211fd895fc52b81d522fef0"


@dataclass(frozen=True)
class Trees:
    column_root: int
    roots: tuple
    nodes: tuple

    def _walk(self, node, triple):
        t,u,v = triple
        require(type(t) is type(u) is type(v) is int and t > 0 and u > 0 and v > 0,
                "need three positive integer magnitudes")
        while node >= BASE:
            a,b,c,lo,eq,hi = self.nodes[node-BASE]
            value = a*t+b*u+c*v
            node = lo if value < 0 else (hi if value > 0 else eq)
        require(node >= 0, "ambiguous signed task")
        return node

    def column(self, triple):
        """Look up a task ID, suitable for any of the three released tables."""
        return self._walk(self.column_root, triple)

    def advance(self, state, triple):
        """Update a full replay state in at most seven comparisons."""
        require(type(state) is int and 0 <= state < BASE, "invalid state")
        return self._walk(self.roots[state], triple)


def load(path="model/routed-signs.json"):
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest() == EXPECTED, "unknown comparison graph")
    graph = json.loads(raw)
    return Trees(graph["column"], tuple(graph["roots"]), tuple(map(tuple,graph["nodes"])))


if __name__ == "__main__":
    from algofoundry.routed_replay import load as original

    table, trees = original(), load()
    for history in (((2,4,1),(2,3,4)), ((2,4,3),(2,3,4))):
        state = 0
        for task in history:
            nxt = trees.advance(state,task)
            require(nxt == table.advance(state,task), "different update")
            state = nxt
        print(history, state, table.observe(state))
