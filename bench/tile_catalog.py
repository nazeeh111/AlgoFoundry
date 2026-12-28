"""Build two development menus or a preregistered test after its lock is public."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter_ns,process_time_ns
import json
from algofoundry.tiles import Region,require

FIXTURE="development-1417729"


def encode(x):
    return (json.dumps(x,separators=(",",":"),sort_keys=True)+"\n").encode()


def token(x):
    return sha256(encode(x)).hexdigest()


def save(path,x):
    data=encode(x)
    if path.exists():
        require(path.read_bytes()==data,"different record "+str(path))
        return
    require(not path.is_symlink(),"unsafe output")
    with path.open("xb") as f:
        f.write(data)


def exposed():
    """Preserve the 64 shapes examined before this protocol."""
    rng=Random(1417729)
    for family in ("line","ball"):
        for i in range(4):
            items=[]
            for j in range(8):
                n=rng.choice((28,36,44,52,60))
                d=rng.randrange(4,8)
                w=(1,*sorted(rng.sample(range(2,n//3+1),d-1)))
                items.append((Region(family,n,w),int(j%2==0)))
            yield f"{family}-{i:02d}",items


def specified(seed):
    """Sampling is a pure function of the registered revision and row key."""
    if seed==FIXTURE:
        yield from exposed()
        return
    require(len(seed)==40 and set(seed)<=set("0123456789abcdef"),"study seed")
    for family,scales in (("rotor",(64,80,96,112,128)),("cross",(120,160,192,240,288))):
        taken=set()
        for i in range(32):
            shift=i>=16
            key=f"{family}-{i:02d}"
            items=[]
            for j in range(8):
                for retry in range(4096):
                    origin=f"{seed}/{key}/{j}/{retry}/"
                    def number(field):
                        return int(sha256((origin+field).encode()).hexdigest(),16)
                    d=4+3*shift+number("width")%3
                    n=scales[number("radius")%len(scales)]
                    if shift:
                        # Repeated cheap modes, greater dimension, tied weights.
                        pool=(2,3,4,5,8,13)
                        w=(1,1,*sorted(pool[number("w"+str(k))%len(pool)] for k in range(d-2)))
                    else:
                        candidates=sorted(range(2,17),key=lambda k:(number("rank"+str(k)),k))
                        w=(1,*sorted(candidates[:d-1]))
                    region=Region(family,n,w)
                    if region not in taken:
                        taken.add(region)
                        items.append((region,int(j%2==0)))
                        break
                else:
                    raise ValueError("exhausted duplicate allowance")
            yield key,items


def time_now():
    return process_time_ns(),perf_counter_ns()


def elapsed(start):
    return [x-y for x,y in zip(time_now(),start,strict=True)]


def build(seed,folder):
    folder.mkdir(parents=True,exist_ok=True)
    summary=[]
    measured={}
    for key,group in specified(seed):
        path=folder/(key+".json")
        times=folder/(key+"-time.json")
        if times.exists():
            data=json.loads(path.read_bytes())
            receipt=json.loads(times.read_bytes())
            require(receipt["digest"]==token(data) and data["seed"]==seed and data["key"]==key,"resume")
        else:
            start=time_now()
            exposed_rows=[]
            for region,extra in group:
                public=region.schedule(extra)
                public.update(kind=region.kind,n=region.n,weights=list(region.weights),extra=extra)
                exposed_rows.append(public)
            setup=elapsed(start)
            start=time_now()
            table=[region.calibrate(row) for (region,_),row in zip(group,exposed_rows,strict=True)]
            duration=elapsed(start)
            data=dict(key=key,seed=seed,rows=exposed_rows,table=table)
            receipt=dict(setup=setup,calibration=duration,digest=token(data))
            save(path,data)
            save(times,receipt)
        summary.append([key,token(data)])
        measured[key]=token(receipt)
        print("catalogued",key,flush=True)
    save(folder/"manifest.json",dict(seed=seed,rows=summary,times=measured))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--folder",type=Path,required=True)
    cli.add_argument("--study",action="store_true")
    args=cli.parse_args()
    if args.study:
        from tools.tile_lock import registered
        seed=registered()
    else:
        seed=FIXTURE
    build(seed,args.folder)
