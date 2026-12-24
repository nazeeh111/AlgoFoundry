"""Package only neighboring point heights. The browser solves the selected width."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

def data():
    report=json.loads(Path("results/missing-verified.json").read_bytes())
    values=[report["widths"][str(n)]["bits"] for n in range(4,2052)]
    if not (len(values)==2048 and min(values)>=0 and max(values)<36):
        raise ValueError("width table changed")
    digits="0123456789abcdefghijklmnopqrstuvwxyz"
    heights="".join(digits[v] for v in values)
    return ('"use strict";\nglobalThis.WidthHeights="'+heights+'";\n').encode()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    a=p.parse_args()
    path=Path("demo/width/timeline.js")
    content=data()
    if a.write and not path.exists():
        with path.open("xb") as f:
            f.write(content)
    if not path.exists() or path.read_bytes()!=content:
        raise ValueError("missing or changed timeline")
    print(path,sha256(content).hexdigest())
