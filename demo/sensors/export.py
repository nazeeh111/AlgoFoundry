"""Bind a small offline demonstration to the original weights and trial specifications."""
from pathlib import Path
from argparse import ArgumentParser
from hashlib import sha256
import json
import zlib

here = Path(__file__).resolve().parent
repo = here.parents[1]


def load(path):
    return json.loads((repo/path).read_bytes())


def source():
    study = load("results/reduction/study.json")
    archive = (repo/"results/reduction/history.zlib").read_bytes()
    if sha256(archive).hexdigest() != study["transcript"]:
        raise ValueError("published trace differs")
    items = json.loads(zlib.decompress(archive))["inputs"]
    training = load("results/cancellation/training.json")["growing"]
    versions = training["programs"]
    field = versions[training["checkpoints"][0]["program"]]
    final = load("model/cancellation.json")
    if final != versions[-1] or final["order"] != 2 or field["order"] != 2:
        raise ValueError("wrong weights")
    cases = [s for s in items if s[0] in ("sparse-00","sparse-32","diffuse-00","diffuse-32")]
    data = dict(field=field["weights"], learned=final["weights"], cases=cases,
                seed=study["seed"], source=study["transcript"])
    return ('// Produced by export.py from the committed weights and physical inputs.\n'
            'globalThis.SensorExamples = '+json.dumps(data,separators=(",",":"))+';\n').encode()


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--init", action="store_true")
    path = here/"examples.js"
    proposed = source()
    if parser.parse_args().init:
        with path.open("xb") as out:
            out.write(proposed)
    if proposed != path.read_bytes():
        raise ValueError("examples do not match the trial")
    print("model and input bytes agree")
