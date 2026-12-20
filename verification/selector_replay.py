"""Check replayed selector fits. Compare every scalar, allowing roundoff only."""
from pathlib import Path
from hashlib import sha256
import gzip
import json
from math import isclose
import sys


def compare(a,b,path):
    if type(a)!=type(b):
        raise ValueError("type changed at "+path)
    if isinstance(a,dict):
        if a.keys()!=b.keys():
            raise ValueError("keys changed at "+path)
        for k,v in a.items():
            compare(v,b[k],f"{path}/{k}")
    elif isinstance(a,list):
        if len(a)!=len(b):
            raise ValueError("length changed at "+path)
        for i,(x,y) in enumerate(zip(a,b)):
            compare(x,y,f"{path}/{i}")
    elif isinstance(a,float):
        if not isclose(a,b,abs_tol=1.e-8,rel_tol=1.e-7):
            raise ValueError("floating value differs at "+path)
    elif a!=b:
        raise ValueError("discrete value differs at "+path)


def audit(root):
    equal = total = 0
    for tag in ("selector","selector-test","twins","aggregate"):
        original = Path("results")/tag
        directory = root/tag
        if {p.name for p in original.glob("*.json")}!={p.name for p in directory.glob("*.json")}:
            raise ValueError("missing or extra records")
        for p in sorted(original.glob("*.json")):
            a = p.read_bytes()
            b = (directory/p.name).read_bytes()
            total += 1
            equal += a==b
            if p.name=="freeze.json":
                for obj,base in [(a,original),(b,directory)]:
                    for filename,expected in json.loads(obj).items():
                        if sha256((base/filename).read_bytes()).hexdigest()!=expected:
                            raise ValueError("bad freeze manifest")
            else:
                compare(json.loads(a),json.loads(b),str(p))
    path="selector-matrices.json.gz"
    if gzip.decompress((root/path).read_bytes())!=gzip.decompress((Path("results")/path).read_bytes()):
        raise ValueError("replayed matrices differ")
    print(f"All selector and matched-pair outputs agree. {equal}/{total} JSON files byte-identical.")


if __name__=="__main__":
    audit(Path(sys.argv[1] if len(sys.argv)>1 else "build"))
