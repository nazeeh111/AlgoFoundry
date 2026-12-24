"""Keep the original certificate text, including integers beyond binary64."""
from pathlib import Path
import argparse
import json


def record():
    raw=Path("results/staircase.json").read_text()
    check=json.loads(raw)
    if check["width"]!=281474976713251 or check["precision"]!=72:
        raise ValueError("fixed width or precision changed")
    return ('"use strict";\nglobalThis.WidthRecord='+json.dumps(raw)+';\n').encode()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    a=p.parse_args()
    out=Path("demo/width/record.js")
    data=record()
    if a.write and not out.exists():
        with out.open("xb") as h:
            h.write(data)
    if not out.is_file() or out.read_bytes()!=data:
        raise ValueError("wrong browser certificate")
    print(out,len(data))
