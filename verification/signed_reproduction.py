"""Read a separate one-worker replication against the scored log files."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,math

def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def report(receipts,original):
    clock = {"prepare":0.,"inference":0.,"wall":0.}
    counts = {"prompts":0,"tokens":0,"padded":0}
    names = [f"{i:03}.json" for i in range(32)]
    check(sorted(f.name for f in original.glob("*.json"))==names,"scored inventory")
    checks = receipts["batches"]
    check(sorted(checks)==names,"replica inventory")
    for name in names:
        record = checks[name]
        data = (original/name).read_bytes()
        check(sha256(data).hexdigest()==record["checksum"],"changed prediction")
        rows = json.loads(data)
        check(len(rows)==12,"changed batch")
        events = [z for row in rows.values() for z in row["branch"]+row["repair"]]
        check(record["prompts"]==len(events)*2 and
              sum(sum(e["tokens"]) for e in events)==record["tokens"]<=record["padded"],
              "counts")
        for k in counts:
            counts[k]+=record[k]
        clock["prepare"]+=record["setup"]["cpu"]
        clock["inference"]+=record["time"]["cpu"]
        clock["wall"]+=record["time"]["wall"]
    check(set(receipts["attempts"])=={"load-000","load-001","finish-001"},"invocations")
    for j in (0,1):
        d=receipts["attempts"][f"load-{j:03}"]
        check(d["workers"]==1 and d["incoming"]==names[3*j:],"input queue")
        check(d["model"]=="7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa",
              "frozen weights")
    check(all(math.isfinite(v) and v>=0 for v in clock.values()),"invalid clocks")
    return dict(batches=len(names),**counts,**clock)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--receipts",type=Path,default=Path("results/signed-reproduction.json"))
    p.add_argument("--original",type=Path,default=Path("results/signed/language"))
    a=p.parse_args()
    print(report(json.loads(a.receipts.read_bytes()),a.original))
