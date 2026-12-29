"""Identify which replay state a resettable signed-task learner occupies.

The caller sees five integer weights. On each request the probe callback
must feed the given triple to the same chronological replay learner and
return its resulting five weights. If reset is true, first restore the
original learner including its history. Use only on a diagnostic copy.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.routed import require

# Input columns in the generated model. Checked against the task extractor.
MENU = {2: (3,1,1), 5: (2,1,4), 6: (2,3,4), 7: (2,4,1), 11: (4,2,1)}


def response(value):
    v = tuple(value)
    require(len(v) == 5 and all(type(x) is int for x in v), "expected five integer weights")
    return v


@dataclass(frozen=True)
class Diagnosis:
    state: int
    queries: tuple


def load(path="model/replay-probes.json"):
    """Read the complete diagnostic decision trees once."""
    data = Path(path).read_bytes()
    require(sha256(data).hexdigest() == "db6357ac7100b70a344b1a2d7f5a2ede9e6a77640a8f62bc1cbfeb0658162f05",
            "changed diagnostic parameters")
    program = json.loads(data)
    require(program["menu"] == sorted(MENU), "different probe menu")
    return {tuple(label): node for label,node in program["policy"]}


def diagnose(policy, initial, probe):
    """Return the initial state number and a trace, never the post-test state."""
    label = response(initial)
    require(label in policy, "unknown initial weights")
    node = policy[label]
    steps = []
    while type(node) is not int:
        reset, index, branches = node
        task = MENU[index]
        value = response(probe(task, reset))
        steps.append((reset, task, value))
        node = next((child for shown,child in branches if tuple(shown) == value), None)
        require(node is not None, "observation inconsistent with replay")
    return Diagnosis(node, tuple(steps))


if __name__ == "__main__":
    from algofoundry.routed_replay import load as machine

    # The simulator can see its state. The diagnostic tree receives outputs only.
    m = machine()
    program = load()
    for first in ((2,4,1), (2,4,3)):
        start = m.advance(0, first)
        current = start

        def ask(v, reset):
            global current
            current = m.advance(start if reset else current, v)
            return m.observe(current)

        answer = diagnose(program, m.observe(start), ask)
        require(answer.state == start, "misdiagnosis")
        print("hidden first task", first, "initial weights", m.observe(start))
        print("detected state", answer.state, "using", answer.queries)
