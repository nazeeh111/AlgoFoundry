"""Construct isolated coding statements, pilot search schedules and full prices.

The calibration pass enumerates all 32 complete prediction programs.
A deployed acquisition policy can access only the stripped schedules
and a callback that tests a proposed ID against a binary contract.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from algofoundry.air_chart import chart
from algofoundry.rice_codec import ORDER,frame,restore
from algofoundry.train_correction import read,save,clock,duration
from algofoundry.two_attempts import require
from .air_data import batches
from .centering_data import digest


def measure(row):
    array=row["values"]
    pay=[]
    watch=sha256()
    for code in ORDER:
        data,_=frame(array,code)
        pay.append(len(data))
        watch.update(len(data).to_bytes(4,"big"))
        watch.update(data)
        require(restore(data)==(array,code),"irreversible predictor")
    n=sum(a is not None for a in array)
    return dict(pay=pay,limit=min(pay)+(n+511)//512,frames=watch.hexdigest())


def calibrate(part,out,timing):
    if part=="study":
        from tools.air_lock import verify
        verify()
    stamp=clock()
    data=list(batches(part))
    loaded=duration(stamp)
    out.mkdir(exist_ok=True,parents=True)
    timing.mkdir(exist_ok=True,parents=True)
    for key,group in data:
        result=out/(key+".json")
        times=timing/(key+".json")
        origin=digest(group)
        if times.exists():
            stored=read(result)
            require(stored["origin"]==origin and read(times)["record"]==digest(stored),"input mismatch")
            continue
        stamp=clock()
        traces=[dict(chart(r["values"]),key=r["key"],sites=r["sites"]) for r in group]
        pilot=duration(stamp)
        stamp=clock()
        labels=[measure(r) for r in group]
        full=duration(stamp)
        record=dict(name=key,origin=origin,traces=traces,calibration=labels)
        save(result,record)
        save(times,dict(record=digest(record),pilot=pilot,full=full))
        print(key,len(group),"complete",flush=True)
    if not (timing/"load.json").exists():
        save(timing/"load.json",dict(inputs=digest(data),load=loaded))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("part",choices=("pilot","study"))
    for name in ("out","timing"):
        p.add_argument("--"+name,type=Path,required=True)
    calibrate(**vars(p.parse_args()))
