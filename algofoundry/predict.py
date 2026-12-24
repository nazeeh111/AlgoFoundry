"""Use the 32-weight or experimental two-law policy on cycles or surfaces.

The model receives the gain and the real optimum. With no --bits an
independent reference procedure finds the gain first. No reference
numerator can be returned in place of a failed model proposal.
"""
from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
from safetensors.numpy import load

from .adjacent import chain
from .adjacent_signals import Sensors
from .marginal import Rule,INPUTS
from .marginal_controls import Priority
from .marginal_trial import adaptive,play,test
from .prediction import Prediction
from .response_solver import real,threshold
from .rounding import frame
from .scan import check
from .scan_search import read,save
from verification.prediction import verify


WEIGHTS="325459f9b36b677365596c02f181c0d096d9f0041901409b6adbfbe82359f57c"
TWO_LAWS="0e92f57b7976c27718cae903de3239c1f92201d22038f8cee797b9cb8467f6dc"
ROOT=Path(__file__).resolve().parent.parent


def actor(updates=288,root=ROOT):
    check(updates in (0,96,192,288),"invalid checkpoint")
    if updates==288:
        data=(root/"model/marginal.safetensors").read_bytes()
        card=read(root/"model/marginal.json")
        check(sha256(data).hexdigest()==card["sha256"]==WEIGHTS and
              card["features"]==list(INPUTS),"unexpected policy file")
        params={k:v.tolist() for k,v in load(data).items()}
        check(params==card["weights"],"mismatched parameter tensors")
    else:
        data=read(root/"results/marginal-fit/learn-101.json")
        check(data["seed"]==101 and data["mode"]=="learn","unexpected training run")
        params=data["checkpoints"][str(updates)]
    return Priority(f"learn-{updates}-101","mixture",Rule(params))


def remaining_law(root=ROOT):
    raw=(root/"model/remaining.json").read_bytes()
    check(sha256(raw).hexdigest()==TWO_LAWS,"unexpected scheduled policy")
    return json.loads(raw)


def propose(item,updates=288,budget=1,bits=None,*,remaining=False):
    """A failed proposal is recorded with its exact price and no substitute."""
    check(budget in (1,8),"use either one or eight terminal tests")
    check(bits is None or type(bits) is int and 0<=bits<=80,"use a fractional depth from 0 through 80")
    if remaining:
        check(updates==288 and budget==1,"the two-law fit has one proposal and no update selector")
    spec=Prediction.parse(item["spec"])
    observations=item.get("readings")
    if observations is not None:
        check(len(observations)==len(spec.sites),"one input per site, in the given order")
        check(all(type(v) in (str,int) for v in observations),"use integers or rational strings")
        observations=list(map(F,observations))
    positive,root=real(spec)
    base=frame(positive)
    proof=None
    if bits is None:
        ref=threshold(positive,root)
        check(ref["status"]=="success","minimum unresolved at the reference cap")
        proof=ref["proof"]
        nodes=verify(proof)
        bits=proof["bits"]
    C=1<<bits
    schedule=chain(base,C)
    sensors=Sensors.make(positive,C,schedule)
    if remaining:
        from .remaining import trial
        attempts=[trial((positive,C,schedule,sensors),remaining_law())[0]]
    elif budget==1:
        coords,path=play(schedule,sensors,actor(updates))
        attempts=[test(positive,C,coords,path)]
    else:
        attempts=adaptive(positive,C,schedule,sensors,actor(updates))["history"]
    result=dict(family=spec.family,order=sensors.order,updates=updates,budget=budget,
                sites=spec.sites,bits=bits,denominator=C,real=str(positive.real),
                allowed_numerator=str(positive.limit*C),attempts=attempts,
                first_success=None,origin="reference" if proof else "supplied")
    if remaining:
        del result["updates"]
        result.update(policy="remaining",training_cases=3)
    if proof:
        result["reference_work"]=ref["work"]
        result["lower_nodes"]=nodes
    for i,record in enumerate(attempts,1):
        if record["success"]:
            x=list(spec.construct(record["coords"],C))
            check(spec.test(x,C)==record["cost"]<=positive.limit*C,"invalid witness")
            result.update(first_success=i,numerator=x,
                          excess=str(F(record["cost"],C)/positive.real-1))
            if observations is not None:
                result["value"]=str(sum(a*b for a,b in zip(x,observations,strict=True))/C)
            if proof:
                proof={**proof,"x":x}
                check(verify(proof)==nodes,"witness did not preserve the proof")
            return result,proof
    return result,None


def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,help="JSON object with spec and optional readings")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--updates",type=int,choices=(0,96,192,288),default=288)
    mode.add_argument("--remaining",action="store_true",help="use the experimental schedule trained on three examples")
    p.add_argument("--budget",type=int,choices=(1,8),default=1)
    p.add_argument("--bits",type=int,help="skip the reference calculation and supply a gain exponent")
    p.add_argument("--proof",type=Path,help="write a minimum proof only if the model supplies a valid vector")
    p.add_argument("--report",type=Path,help="save all attempts, including misses")
    a=p.parse_args(argv)
    if a.bits is not None and a.proof:
        p.error("--bits supplies a depth and skips the proof. Omit --bits to certify a minimum.")
    if a.proof and a.proof==a.report:
        p.error("use separate output paths for report and proof")
    try:
        result,proof=propose(read(a.input),a.updates,a.budget,a.bits,remaining=a.remaining)
        # Check for conflicting files before writing either output.
        outputs=[(a.report,result),(a.proof,proof)]
        for file,payload in outputs:
            if file and file.exists():
                canonical=(json.dumps(payload,separators=(",",":"),sort_keys=True)+"\n").encode()
                check(payload is not None and file.read_bytes()==canonical,
                      f"existing output differs at {file}. Use a new filename")
        for file,payload in outputs:
            if file and payload is not None:
                file.parent.mkdir(exist_ok=True,parents=True)
                save(file,payload)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,TypeError,KeyError,IndexError,ArithmeticError) as error:
        p.error(str(error))
    if result["first_success"] is None:
        p.exit(3,"No acceptable proposal within budget. No new proof was written.\n")


if __name__=="__main__":
    main()
