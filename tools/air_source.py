"""Make an exact two-column extract of Chen (2017) from the 12 station CSVs."""
from argparse import ArgumentParser
from csv import reader
from datetime import datetime,timedelta
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

COUNT=35064
START=datetime(2013,3,1)
CREDIT="""Song Chen (2017), Beijing Multi-Site Air Quality, UCI Machine Learning Repository.
https://doi.org/10.24432/C5RK5G    CC BY 4.0    https://creativecommons.org/licenses/by/4.0/
PM2.5 and DEWP only, scaled exactly by ten. Blank denotes NA. Times from
2013-03-01 00 through 2017-02-28 23 inclusive in the original hourly order.
This extract omits other columns. It preserves missing measurements.
"""


def require(ok,message):
    if not ok:
        raise ValueError(message)


def scale(s):
    if s=="NA":
        return ""
    x=Decimal(s)*10
    require(-32768<=x<=32767 and int(x)==x,"inexact or overflowing measurement")
    return str(int(x))


def stations(folder):
    times=[START+timedelta(hours=j) for j in range(COUNT)]
    grid=[[str(j),str(t.year),str(t.month),str(t.day),str(t.hour)] for j,t in enumerate(times,1)]
    files={"CREDIT.txt":CREDIT.encode()}
    records={}
    for src in sorted(folder.glob("PRSA_Data_*_20130301-20170228.csv")):
        name=src.name.split("_")[2]
        require(name.isalpha() and name.isascii() and name not in records,"bad station")
        values=["pm25_x10,dewpoint_x10"]
        with src.open(encoding="ascii",newline="") as stream:
            fields=reader(stream)
            header=next(fields)
            require(header[:5]==["No","year","month","day","hour"] and
                    header[-1]=="station" and len(header)==18,"wrong layout")
            i,j=map(header.index,("PM2.5","DEWP"))
            for actual,expected in zip(fields,grid,strict=True):
                require(len(actual)==len(header) and actual[:5]==expected and actual[-1]==name,
                        "missing or misordered observation in "+name)
                values.append(scale(actual[i])+","+scale(actual[j]))
        data=("\n".join(values)+"\n").encode()
        files[name+".csv"]=data
        records[name]=dict(filename=src.name,source=sha256(src.read_bytes()).hexdigest(),
                           extract=sha256(data).hexdigest())
        print(name,len(values)-1,flush=True)
    require(len(records)==12,"all 12 sites required")
    return files,dict(credit=CREDIT,stations=records)


def run(source,archive,manifest):
    files,info=stations(source)
    data=(json.dumps(info,sort_keys=True,indent=2)+"\n").encode()
    if not manifest.exists():
        with manifest.open("xb") as f:
            f.write(data)
    require(data==manifest.read_bytes(),"different measurements or provenance")
    if not archive.exists():
        buf=BytesIO()
        with ZipFile(buf,"w") as output:
            for name,content in sorted(files.items()):
                record=ZipInfo(name,(2026,12,27,0,0,0))
                record.create_system=3
                record.external_attr=0o100644<<16
                output.writestr(record,content,compress_type=ZIP_DEFLATED,compresslevel=8)
        with archive.open("xb") as f:
            f.write(buf.getvalue())
    with ZipFile(archive) as z:
        require(len(z.namelist())==len(files) and
                {name:z.read(name) for name in z.namelist()}==files,"extract mismatch")
    print("Hours verified",COUNT*12,sha256(archive.read_bytes()).hexdigest())


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path,help="Directory of the original 12 PRSA CSVs")
    p.add_argument("--archive",type=Path,default=Path("data/air/stations.zip"))
    p.add_argument("--manifest",type=Path,default=Path("data/air/manifest.json"))
    run(**vars(p.parse_args()))
