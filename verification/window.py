"""Verify the new triples, the arithmetic comparisons and fallback certificates."""
from fractions import Fraction as F
from hashlib import sha256
from math import isfinite
from pathlib import Path
import argparse
import json
import runpy

here=Path(__file__).parent
band=runpy.run_path(str(here/"band.py"))
check=band["check"]


def read(p):
    return json.loads(p.read_bytes())


def integer_bounds():
    # For X >= 2^20, |l|/X <= 4/2^20 and l^2/sqrt(X) <= 1/64.
    a=F(4,2**20)
    relative=F("1.00001")
    small=F(".99999")
    L=3-a
    U=3+a
    V=3+2*a
    check((L/3)**4*(L/3)>small**2 and (U/3)**4*(V/3)<relative**2,"relative phase")
    check(U*U*V/(18*64)**2<F(".0046")**2,"phase remainder")
    e=F(".000565")
    n=3*2**20
    check(n*e*e>1,"normal scale")
    check(F(".5624")<L*L/16 and U*V/16<F(".5626"),"center step")
    check(F(".0046")+2*e*F(".5626")<F(".0053") and
          F("1.563")/(n-1)+F("1.01")*e*F(".0046")<F(".000004"),"center displacement")
    check(F(".019")**2+F(".0053")+2*F(".000004")+F(33,n)<F(".00857"),"center margin")
    for parity in (0,1):
        # Compare squares to avoid rounding of radicals. Enumerate the
        # period of the dyadic residues independently of the formula.
        for m in range(6):
            for b in range(1,9):
                if b%3==0:
                    k=4+parity
                else:
                    t=next(r for r in range(3) if b in (2**r,9-2**r))
                    k=3+(-m-t)%3
                def square(j):
                    r=(2**(m+j)*b)%9
                    return F(3*(1+parity)*min(r,9-r)**2,4**(j+1))
                check(square(k)<F(".1625")**2 and square(k-1)>F(".2165")**2,"residues")
    step=F(".00028")
    check(U*V/(4*2**13)<step,"step bound")
    hi=relative*F(".1625")+F(".0046")
    lo=small*F(".2165")-F(".0046")
    check(F(".2000")-hi-F("1.25")*e>25*((step/2+F(1,n))**2+F(".32")*e+F(38,n)),
          "high acceptance")
    check(lo>F(".2001")+6*e+F(500,n),"high rejection")


def early_triples(root,summary):
    # These six observations establish the last exception and first hit.
    # Recompute each from its own certificate before trusting the aggregate.
    certify=runpy.run_path(str(here/"missing.py"))["certificate"]
    observed={}
    for n in (774,775,776,1536,1537,1538):
        first=4+32*((n-4)//32)
        data=read(root/"missing"/f"range-{first:05d}.json")[str(n)]["certificate"]
        check(data["width"]==n,"wrong original width")
        observed[n]=certify(data)["bits"]
        check(observed[n]==summary[str(n)]["bits"],"changed early triple")
    return observed


def verify(root,folder,clocks,out):
    integer_bounds()
    manifest=read(folder/"inputs.json")
    check(manifest["lock"]=="935408a47b50c0526bbf19ae492c543c9d0b1404" and
          all(sha256(Path(k).read_bytes()).hexdigest()==v for k,v in manifest["files"].items()),
          "protocol or source changed")
    check(manifest==read(clocks/"inputs.json"),"clock inventory")
    records={}
    prices={}
    def audit(name,n):
        path=folder/(name+".json")
        c=read(clocks/path.name)
        check(manifest["widths"][name]==n and c["digest"]==sha256(path.read_bytes()).hexdigest()
              and all(isfinite(c[k]) and c[k]>=0 for k in ("cpu","wall")),"clock mismatch")
        row=read(path)
        check(row["width"]==n and name not in records,"record mismatch")
        records[name]=dict(row) if row["bits"] is None else band["verify"](row)
        prices[name]=dict(cpu=c["cpu"],wall=c["wall"])
        return row["bits"]
    triples=[]
    old=read(root/"missing-verified.json")["widths"]
    initial=early_triples(root,old)
    for r in range(8,20):
        mid=3*((1<<r)+(1 if r%2==0 else -1))+4
        found=[initial[mid+j] if r<=9 else audit(f"triple-{r}-{j+1}",mid+j)
               for j in (-1,0,1)]
        high=2*r+3*((r//2+2)//3)+3
        expected=[high,2*r+2,high]
        triples.append(dict(r=r,width=mid,actual=found,predicted=expected,match=found==expected))
    fallback=[]
    for path in sorted((root/"wide").glob("band-*.json")):
        obj=read(path)
        for index,row in enumerate(obj["rows"]):
            if row["minimum"] is None:
                key=f'fallback-{obj["exponent"]}-{index:03}'
                bits=audit(key,row["width"])
                check(bits is None or bits<=row["upper"],"incompatible upper bound")
                fallback.append(dict(width=row["width"],upper=row["upper"],bits=bits))
                if len(fallback)%16==0:
                    print(len(fallback),"additional cases",flush=True)
    check(len(fallback)==74,"incomplete fallback")
    for r in range(7,14):
        n=4+(1<<r)
        check(audit(f"old-{r}",n)==old[str(n)]["bits"],"different rank threshold")
    for n in (100,199,775,1536,1537,1538,12292):
        check(audit(f"extra-{n}",n)==old[str(n)]["bits"],"different old threshold")
    check(set(records)==set(manifest["widths"]) and
          {p.stem for p in folder.glob("*.json")}==set(records)|{"inputs"},"inventory")
    result=dict(triples=triples,additional=fallback,records=records,timing=prices,
                total=sum(v["bits"] is not None for v in records.values()))
    serial=(json.dumps(result,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode()
    if out.exists():
        check(out.read_bytes()==serial,"different report")
    else:
        with out.open("xb") as f:
            f.write(serial)
    print(result["total"],"verified of",len(records),"batches",
          [r["r"] for r in triples if not r["match"]],"exceptional exponents")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,required=True)
    p.add_argument("--clocks",type=Path,required=True)
    p.add_argument("--root",type=Path,default=Path("results"))
    p.add_argument("--out",type=Path,required=True)
    verify(**vars(p.parse_args()))
