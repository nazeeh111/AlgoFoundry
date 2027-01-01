"""Package the entire 16-call policy with ten exact four-event instruments."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from algofoundry.quiet_acquire import system, load
from algofoundry.quiet_active import load as trained
from algofoundry.quiet_balance import IDS, PROGRAMS, bits
from verification.acquire import lower


def bundle():
    game = system()
    indices = tuple(bits(game.all_replies))

    def projection(flags):
        return format(sum(1 << k for k, r in enumerate(indices) if flags >> r & 1), "x")

    classes = {j: k for k, mask in enumerate(game.classes) for j in bits(mask)}
    changes = {f"{t:x}.{projection(u)}.{b}": i for (t, u, b), i in load().edits.items()}
    proof = lower()
    return dict(candidates=[[j, classes[i], PROGRAMS[j]] for i, j in enumerate(IDS)],
                weights=trained().counts, edits=changes, codes=indices,
                envelopes=[projection(g) for g in game.possible], base=proof["base"], add=proof["add"])


def build():
    page = (HERE/"page.html").read_text()
    for name in ("style.css", "model", "core.js", "view.js"):
        text = (json.dumps(bundle(), sort_keys=True, separators=(",", ":")) if name == "model"
                else (HERE/name).read_text())
        marker = "/* "+name+" */"
        if page.count(marker) != 1 or "</script" in text.lower() or "</style" in text.lower():
            raise ValueError("unsafe or missing component")
        page = page.replace(marker, text)
    return page.encode()


if __name__ == "__main__":
    output = HERE/"index.html"
    raw = build()
    if sys.argv[1:] == ["--create"]:
        with output.open("xb") as f:
            f.write(raw)
    if output.read_bytes() != raw:
        raise ValueError("offline copy differs")
    print("Offline label laboratory", len(raw), sha256(raw).hexdigest())
