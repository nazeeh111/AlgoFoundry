"""Project the actual trained policies to a standalone JavaScript data file."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import zlib

ROOT = Path(__file__).resolve().parents[2]


def source():
    blob = (ROOT/"model/response.json").read_bytes()
    stored = json.loads(zlib.decompress((ROOT/"results/response/training.zlib").read_bytes()))
    if stored["policies"]["final"] != json.loads(blob):
        raise ValueError("model and archive disagree")
    outputs = {k: stored["policies"][k]["weights"] for k in ("initial", "counts", "paths", "final")}
    outputs["source"] = sha256(blob).hexdigest()
    return ('"use strict";\nglobalThis.BoundaryWeights = '+
            json.dumps(outputs, sort_keys=True, separators=(",",":"))+";\n").encode()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true")
    data = source()
    path = Path(__file__).with_name("weights.js")
    if parser.parse_args().create:
        with path.open("xb") as stream:
            stream.write(data)
    if path.read_bytes() != data:
        raise ValueError("embedded policies differ from training record")
    print("verified four policies",len(data),"bytes")
