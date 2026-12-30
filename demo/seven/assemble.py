"""Bundle the exact reachable controller states for one four-event instrument."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import zlib

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OUTPUT = HERE/"index.html"


def extract():
    raw = zlib.decompress((BASE/"model/quiet-game.zlib").read_bytes())
    saved = (BASE/"results/routed/game-deploy.json").read_bytes()
    if sha256(raw).hexdigest()!="dbcf45dca98375761477faff7eeeaa8b0f417413c47adaeeabee078039a112d6" or \
       sha256(saved).hexdigest()!="6441ac0c3b3d6767e3f51845fd77ef2292232fe47f5489f0daae5b05fc473afa":
        raise ValueError("unexpected model or deployment")
    example = json.loads(saved)["meta"]["profile"]
    model = json.loads(raw)
    masks = {d:int(m,16) for d,m in model["replies"] if d in example["order"]}
    root = (1<<len(model["menu"]))-1
    policies = {}
    for tag,items in model["policies"].items():
        table = {int(x,16):(h,w) for x,h,w in items}
        queue,seen = [root],{root}
        rows = {}
        for state in queue:
            height,w = table[state]
            rows[format(state,"x")] = w
            for d in example["order"]:
                if sum(x*(d//3**(5-j)%3-1) for j,x in enumerate(w))<=0:
                    nxt = masks[d]&state
                    if not nxt or table[nxt][0]>=height:
                        raise ValueError("invalid transition")
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
        policies[tag] = rows
    return dict(groups=example["groups"],order=example["order"],policies=policies,
                masks={d:format(m,"x") for d,m in masks.items()})


def build():
    text = (HERE/"page.html").read_text()
    for tag,name in (("style","style.css"),("core","core.js"),("view","view.js"),("instrument",None)):
        data = (HERE/name).read_text() if name else json.dumps(extract(),sort_keys=True,separators=(",",":"))
        key = "/* "+tag+" */"
        if text.count(key)!=1 or "</script" in data.lower() or "</style" in data.lower():
            raise ValueError(tag)
        text = text.replace(key,"\n"+data)
    return text.encode()


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true")
    data = build()
    if parser.parse_args().create:
        with OUTPUT.open("xb") as stream:
            stream.write(data)
    if OUTPUT.read_bytes()!=data:
        raise ValueError("offline copy differs")
    print(OUTPUT.name,len(data),sha256(data).hexdigest())
