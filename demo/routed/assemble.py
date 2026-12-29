"""Build or verify the single-file lab with no external resources."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256

ROOT=Path(__file__).resolve().parent
DEST=ROOT/"index.html"


def build():
    page=(ROOT/"page.html").read_text()
    for name,file in (("STYLE","style.css"),("CORE","core.js"),("GRAPHIC","diagram.js"),("VIEW","view.js")):
        key="/* "+name+" */"
        data=(ROOT/file).read_text()
        if page.count(key)!=1 or "</script" in data.lower() or "</style" in data.lower():
            raise ValueError(file)
        page=page.replace(key,"\n"+data)
    return page.encode()


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true")
    raw=build()
    if parser.parse_args().create:
        with DEST.open("xb") as output:
            output.write(raw)
    if DEST.read_bytes()!=raw:
        raise ValueError("offline file differs from sources")
    print("standalone HTML",len(raw),sha256(raw).hexdigest())
