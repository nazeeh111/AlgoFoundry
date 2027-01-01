"""A cumulative success model trained from paid verification transcripts."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import zlib

from algofoundry.quiet_balance import IDS, bits
from algofoundry.quiet_field import Policy, Planner
from algofoundry.routed import require

MODEL = Path("model/quiet-active.zlib")
DIGEST = "57aa7211cad53f6cc966eca780797e573f7f34cf7ea6a0e0f1597a8baacb653f"


@dataclass(frozen=True)
class Experience:
    tasks: int = 0
    counts: tuple = (0,)*len(IDS)

    def update(self, labels):
        """An episode contributes one hit for each positive program."""
        learned = list(self.counts)
        for j in bits(labels.positives):
            learned[j] += 1
        return Experience(self.tasks+1, tuple(learned))

    def policy(self, planner=None):
        order = sorted(range(len(IDS)), key=lambda i: -self.counts[i])
        return Policy(tuple(order), Planner() if planner is None else planner)


def load(path=MODEL):
    decoder = zlib.decompressobj()
    raw = decoder.decompress(Path(path).read_bytes(), 10000)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
            sha256(raw).hexdigest() == DIGEST, "unexpected active model")
    data = json.loads(raw)
    return Experience(data["tasks"], tuple(data["counts"]))
