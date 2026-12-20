"""Design a dyadic derivative or forecast filter and certify its precision.

Readings are ordered from site 0 to site n. For prediction they run
from the most recent sample into the past. All arithmetic used to
accept the result is exact. The neural model only ranks alternatives.
"""
from fractions import Fraction as F
from pathlib import Path
import argparse
import json
from .scan import check
from .signal import Spec,geometry
from .section_model import Rule
from .section_trial import solve,RULES
from .noise_proof import certification
from verification.noise import certificate

ROOT=Path(__file__).resolve().parents[1]
DEFAULT=ROOT/"model/section.json"


def design(spec,method="learned",model=DEFAULT):
    actor=Rule.load(model) if method=="learned" else method
    region=geometry(spec)
    trial=solve(region,actor)
    if trial["result"] is None:
        raise ValueError("Search stopped without a proof. Reason "+trial["status"])
    cert=certification(region,trial["result"],actor)
    nodes=certificate(cert)
    return cert,dict(method=method,nodes=nodes,work=trial["work"])


def weights(cert):
    sign=1 if cert["future"] else (-1)**cert["k"]
    return [sign*t for t in cert["numerator"]]


def evaluate(cert,samples):
    w=weights(cert)
    check(len(samples)==len(w),"one reading required per node")
    return sum(t*F(str(x)) for t,x in zip(w,samples))/(1<<cert["bits"])


def dynamic_range(w,bits=16):
    check(2<=bits<=32,"expected signed input bit width between 2 and 32")
    a=1<<(bits-1)
    negative=sum(-t for t in w if t<0)
    positive=sum(t for t in w if t>0)
    lo=-a*positive-(a-1)*negative
    hi=(a-1)*positive+a*negative
    return dict(lowest=lo,highest=hi,signed_bits=1+max((-lo-1).bit_length(),hi.bit_length()))


def header(cert):
    certificate(cert)
    row=weights(cert)
    width=dynamic_range(row)["signed_bits"]
    check(width<=64 and cert["bits"]<=62,"int64 interface cannot fit this filter")
    # Every partial sum has a magnitude range inside the final range
    # since all unprocessed samples may be zero.
    lines=["/* Exact dyadic numerator on signed 16-bit readings, unit spacing.",
           " * Input runs from node zero to the final sample. Divide the result",
           " * by AF_DENOMINATOR in the caller using its own rounding policy.",
           f" * Worst-case signed accumulator width is {width} bits. */",
           "#ifndef ALGOFOUNDRY_FILTER_H","#define ALGOFOUNDRY_FILTER_H","#include <stdint.h>",
           f"#define AF_SAMPLES {len(row)}",f"#define AF_FRACTION_BITS {cert['bits']}",
           "#define AF_DENOMINATOR (INT64_C(1) << AF_FRACTION_BITS)",
           "static inline int64_t af_numerator(const int16_t x[AF_SAMPLES]) {",
           "    int64_t total = 0;"]
    for j,w in enumerate(row):
        if w:
            lines.append(f"    total {'+=' if w>0 else '-='} INT64_C({abs(w)}) * x[{j}];")
    lines+=["    return total;","}","#endif",""]
    return "\n".join(lines)


def describe(cert):
    certificate(cert)
    gain=1<<cert["bits"]
    r=F(cert["real"])
    norm=F(sum(abs(a)*b for a,b in zip(cert["numerator"],cert["noise"])),gain)
    row=weights(cert)
    return dict(samples=len(row),degree=cert["k"],future=cert["future"],numerator=row,
                denominator=gain,fractional_bits=cert["bits"],noise_bound=str(norm),
                real_minimum=str(r),relative_excess=str(norm/r-1),
                signed16_accumulator=dynamic_range(row))


def commit_outputs(outputs):
    check(len(set(p.resolve() for p,_ in outputs))==len(outputs),"duplicate output filename")
    for path,data in outputs:
        check(not path.exists() or (path.is_file() and path.read_bytes()==data),
              f"existing output differs at {path}")
    for path,data in outputs:
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as handle:
                handle.write(data)
        check(path.read_bytes()==data,"different output bytes")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--degree",type=int,help="degree of polynomials on which exactness is required")
    p.add_argument("--samples",type=int,help="number of inputs including site zero")
    p.add_argument("--future",nargs="+",type=int,help="future offsets to sum, omit for kth derivative")
    p.add_argument("--noise",type=int,nargs="+",help="positive integer error budget per site")
    p.add_argument("--tolerance",default="1/100",help="relative slack as fraction or decimal")
    p.add_argument("--method",choices=("learned",*RULES),default="learned")
    p.add_argument("--model",type=Path,default=DEFAULT)
    p.add_argument("--read",type=Path,help="verify and deploy an existing certificate")
    p.add_argument("--input",nargs="+",help="integer, decimal or rational readings")
    p.add_argument("--proof",type=Path,help="new certificate JSON file")
    p.add_argument("--header",type=Path,help="new self-contained C header for signed 16-bit readings")
    o=p.parse_args()
    try:
        if o.read:
            check(o.degree is None and o.samples is None and not o.future and not o.noise and
                  o.method=="learned" and o.model==DEFAULT and o.tolerance=="1/100",
                  "do not mix filter options with --read")
            cert=json.loads(o.read.read_bytes())
            details=dict(method="certificate",nodes=certificate(cert))
        else:
            check(o.degree is not None and o.samples is not None,"provide --degree and --samples")
            spec=Spec(o.degree,o.samples-1,tuple(o.future or []),tuple(o.noise or []),
                      str(F(o.tolerance)))
            cert,details=design(spec,o.method,o.model)
        report=describe(cert)
        report.update(details)
        if o.input:
            report["value"]=str(evaluate(cert,o.input))
        outputs=[]
        if o.proof:
            outputs.append((o.proof,(json.dumps(cert,sort_keys=True,separators=(",",":"))+"\n").encode()))
        if o.header:
            outputs.append((o.header,header(cert).encode()))
        commit_outputs(outputs)
        print(json.dumps(report,indent=2))
    except (ValueError,ZeroDivisionError,KeyError,IndexError,TypeError,ArithmeticError,OSError) as e:
        p.error(str(e))


if __name__=="__main__":
    main()
