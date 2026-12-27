"""All family orders. Share identical prefixes, never labels across siblings."""
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path

from algofoundry.train_correction import clock,duration,read,save
from algofoundry.two_attempts import require
from .centering_data import GROUPS,digest
from .center_training import update,stock

LETTERS = "HAWF"


def recover(stage,known):
    out = [dict(r) for r in known]
    out.extend({} for _ in range(stage["n"]-len(out)))
    for call in stage["trace"]:
        for i,j,failed in call["asks"]:
            require(j not in out[i],"duplicated price")
            out[i][j] = bool(failed)
    require(sum(map(len,out))==stage["queries"],"label cache")
    return out


def run(inputs,folder,out,timing):
    data = read(inputs)
    rows = stock(data,folder)
    header = dict(inputs=digest(data),traces=digest(rows))
    blocks = {a:[i for i,v in enumerate(data) if v["spec"]["family"]==name]
              for a,name in zip(LETTERS,GROUPS,strict=True)}
    require([len(v) for v in blocks.values()]==[216,216,192,192],"coverage")
    for path in out,timing:
        path.mkdir(exist_ok=True,parents=True)
    expected = {}
    def walk(word,ids,cache):
        for a in LETTERS:
            if a in word:
                continue
            name = word+a
            keys = ids+blocks[a]
            file = out/(name+".json")
            watch = timing/(name+".json")
            if watch.exists():
                doc = read(file)
                require(doc["order"]==name and doc["source"]==header and
                        digest(doc)==read(watch)["receipt"],"stale prefix")
                stage = doc["fit"]
                learned = recover(stage,cache)
            else:
                start = clock()
                learned,stage = update([data[j] for j in keys],[rows[j] for j in keys],
                                       cache,"conditional")
                elapsed = duration(start)
                doc = dict(source=header,order=name,fit=stage)
                save(file,doc)
                save(watch,dict(receipt=digest(doc),fit=elapsed))
            subset = "".join(sorted(name))
            require(stage["n"]==len(keys) and
                    expected.setdefault(subset,stage["weights"])==stage["weights"],
                    "training order affected exact solution")
            print(name,stage["queries"],stage["trace"][-1]["loss"],flush=True)
            walk(name,keys,learned)
    walk("",[],[])
    require(len(expected)==15,"coverage")
    counts = {k:read(out/(k+".json"))["fit"]["queries"]
              for k in map("".join,permutations(LETTERS))}
    print("schedules",sorted(counts.items(),key=lambda kv:(kv[1],kv[0])),flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for item in ("inputs","folder","out","timing"):
        p.add_argument("--"+item,type=Path,required=True)
    run(**vars(p.parse_args()))
