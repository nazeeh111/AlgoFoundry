"""Use the learned grammar with an arbitrary complete table of gate outputs."""
from hashlib import sha256
from pathlib import Path
import json

from algofoundry.gatecodec import compile_image, ensure, locations, sections
from algofoundry.gatesearch import refine

PATH = Path("model/gates.json")
DIGEST = "33475c8137f5abfde3d78aae292dc9fdfdd32c65749b0ce9941fe411b5199e0f"


def load(stage="components", path=PATH):
    b = Path(path).read_bytes()
    ensure(sha256(b).hexdigest() == DIGEST, "unexpected gate weights")
    return tuple(map(tuple, json.loads(b)[stage]))


def discover(words, fraction, library=None):
    """Fit a bit-exact program on 65,536 words, keeping its complete fit history.

    Supply fraction=7 for bfloat16 or 10 for binary16. The fixed nonfinite
    mapping is +infinity -> +infinity, -infinity -> -0 and any NaN ->
    positive canonical quiet NaN. A mismatch is rejected.
    """
    y = tuple(words)
    ensure(fraction in (7, 10) and len(y) == 65536, "expected a full gate table")
    ensure(all(type(v) is int and 0 <= v < 65536 for v in y), "expected 16-bit words")
    if library is None:
        library = load()
    decisions, history = {}, {}
    for start in locations(sections(y, fraction)):
        best, calls, visits = refine(y[start:start+64], library)
        decisions[start] = best
        history[start] = (calls, visits)
    program = compile_image(y, fraction, library, decisions)
    ensure(all(program.evaluate(i, library) == v for i, v in enumerate(y)), "gate check failed")
    return program, history
