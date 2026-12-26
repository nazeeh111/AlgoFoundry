"""Assemble intact language batches under the published scheduling rule.

Use a fresh output directory for the first complete record. Once the
other run finishes, --replication checks both inputs against the chosen
batches without changing any scores. No controller performance is read.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from algofoundry.scan_search import read,save
from algofoundry.two_attempts import require


def put_file(src,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    if dest.exists():
        require(src.read_bytes()==dest.read_bytes(),"previous output differs")
    else:
        copyfile(src,dest)


def batches(root):
    f=root/"field/frozen"
    t=root/"timing/frozen"
    ready={p.name for p in t.glob("*.json")}
    require(ready=={p.name for p in f.glob("*.json")},"incomplete time or result")
    for name in ready:
        require(read(t/name)["digest"]==sha256((f/name).read_bytes()).hexdigest(),"stale batch "+name)
    return ready


def clocks(root):
    return [read(p) for p in sorted((root/"timing").glob("qwen-load-*.json"))]


def agree(one,two,names):
    for name in names:
        a,b=(q/"field/frozen"/name for q in (one,two))
        require(a.read_bytes()==b.read_bytes(),"different logits "+name)


def assemble(original,replay,dest,replication=False):
    require(len({x.resolve() for x in (original,replay,dest)})==3,"separate archive required")
    header=read(original/"field/run.json")
    require(header==read(replay/"field/run.json"),"different runs")
    tiny=header["fixtures"]
    n=2 if tiny else 36
    keys=header["keys"]
    require(len(keys)==12*n and len(set(keys))==len(keys),"case count")
    full={f"{i:03}.json" for i in range(n)}
    aperture={f"{i:03}.json" for i in range(n//2,n)}
    require(all(k.startswith("heat-" if i<6*n else "aperture-") for i,k in enumerate(keys)),
            "noncontiguous domains")
    a,b=batches(original),batches(replay)
    require(a<=full and b<=aperture,"unexpected domain")
    require(a==full or (a>=full-aperture and b==aperture),"not ready")
    saved=dest/"timing/selection.json"
    if saved.exists():
        record=read(saved)
        use=set(record["from_replay"])
        require(use in (set(),aperture) and use<=b and (full-use)<=a,"invalid selection")
    else:
        require(not replication,"assemble the initial panel first")
        use=set() if a==full else aperture
        record=dict(from_replay=sorted(use),overlap=sorted(a&b),
                    ascending=sorted(a),independent=sorted(b),
                    loads=[len(clocks(t)) for t in (original,replay)])
    agree(original,replay,sorted(a&b))
    if replication:
        require(a==full and b==aperture and batches(dest)==full,"replication incomplete")
        agree(original,dest,full)
        require(read(original/"field/summary.json")==read(dest/"field/summary.json")
                and read(original/"field/audit.json")==read(dest/"field/audit.json"),
                "different panel result")
        extra={name:read((original if name in use else replay)/"timing/frozen"/name)
               for name in sorted(aperture)}
        workers=[read(p) for p in sorted((replay/"timing").glob("concurrent-*.json"))]
        receipt=dict(identical=sorted(aperture),duplicate=extra,
                     loads={"original":clocks(original),"replay":clocks(replay)},workers=workers)
        save(dest/"timing/replication.json",receipt)
        return
    saved.parent.mkdir(exist_ok=True,parents=True)
    save(saved,record)
    put_file(original/"field/run.json",dest/"field/run.json")
    put_file(original/"timing/load.json",dest/"timing/load.json")
    for key in keys:
        name=key+".json"
        src=original/"field/cases"/name
        stamp=original/"timing/cases"/name
        require(read(stamp)["digest"]==sha256(src.read_bytes()).hexdigest(),"stale regular receipt")
        put_file(src,dest/"field/cases"/name)
        put_file(stamp,dest/"timing/cases"/name)
    for name in sorted(full):
        source=replay if name in use else original
        for part in ("field","timing"):
            put_file(source/part/"frozen"/name,dest/part/"frozen"/name)
    idx=0
    for k,source in enumerate((original,replay)):
        if source==replay and not use:
            continue
        for item in clocks(source)[:record["loads"][k]]:
            save(dest/"timing"/f"qwen-load-{idx:03}.json",item)
            idx+=1
    require(batches(dest)==full,"missing selected batch")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for arg in ("original","replay","dest"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--replication",action="store_true")
    assemble(**vars(parser.parse_args()))
