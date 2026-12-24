"""Cross-check exported weights against raw fits using only the standard library."""
from hashlib import sha256
from math import isfinite,prod
from pathlib import Path
import json
import struct

RUNS={
    "guard":("guard-fit/learn-101",1536,468),
    "period":("period-fit/learn-101",384,252),
    "section":("section-fit/learn-101",768,338),
    "round":("round-fit/learn-101",288,414),
    "round-joint":("round-joint/joint-101",288,414),
    "marginal":("marginal-fit/learn-101",288,32),
}
SMALL=("scan","scan-expanded","round-short")


def require(test,msg):
    if not test:
        raise ValueError(msg)


def shape_and_data(values):
    if isinstance(values,list):
        require(values,"empty weight array")
        rows=[shape_and_data(v) for v in values]
        require(all(row[0]==rows[0][0] for row in rows),"ragged parameters")
        return [len(rows),*rows[0][0]],[x for _,data in rows for x in data]
    require(type(values) in (int,float) and isfinite(values),"nonfinite weight")
    return [],[values]


def tensor(binary,weights):
    require(8<len(binary)<1000000,"weight size")
    size=int.from_bytes(binary[:8],"little")
    require(0<size<=len(binary)-8 and size%8==0,"header size")
    header=json.loads(binary[8:8+size])
    body=memoryview(binary)[8+size:]
    require(set(header)==set(weights),"tensor names")
    cursor=0
    for name,v in sorted(header.items(),key=lambda item:item[1]["data_offsets"][0]):
        shape,items=shape_and_data(weights[name])
        a,b=v["data_offsets"]
        require(v["dtype"]=="F64" and v["shape"]==shape and a==cursor and b-a==8*prod(shape)
                and b<=len(body),"tensor metadata")
        require(body[a:b]==struct.pack("<"+"d"*len(items),*items),"tensor differs from JSON")
        cursor=b
    require(cursor==len(body),"trailing bytes")
    return cursor//8


def verify(get):
    def parsed(path):
        return json.loads(get(path+".json"))
    report={}
    for name,(fit,steps,count) in RUNS.items():
        data=parsed("model/"+name)
        raw=get("model/"+name+".safetensors")
        source=parsed("results/"+fit)
        require(data["seed"]==source["seed"]==101 and
                data.get("steps",data.get("updates"))==steps and
                source["checkpoints"][str(steps)]==data["weights"],"fit mismatch "+name)
        digest=sha256(raw).hexdigest()
        require(digest==data["sha256"],"wrong binary hash")
        require(tensor(raw,data["weights"])==count,"parameter count "+name)
        report[name]=dict(parameters=count,sha256=digest)
    curve=parsed("results/scan/training")["rows"]["active"]["history"]
    require(parsed("model/scan")==curve[-1]["after"]["choice"],"signed recurrence")
    extended=parsed("results/scan-expanded/history")
    require(parsed("model/scan-expanded")==extended["trials"]["step-5"]["after"]["choice"],
            "expanded recurrence")
    program=parsed("results/round-short")
    require(parsed("model/round-short")["weights"]==program["sequence"][-1]["rule"],"priority program")
    for name in SMALL:
        report[name]=dict(sha256=sha256(get("model/"+name+".json")).hexdigest())
    return report


if __name__=="__main__":
    print(json.dumps(verify(lambda key:Path(key).read_bytes()),indent=2))
