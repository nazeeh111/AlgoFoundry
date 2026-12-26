"""Exact minimum bit search with optional filter proposals at an estimated depth.

The estimator uses the volume of the feasible convex hull of the incident
axis endpoints in integer coordinates. It receives no successful numerator
or minimum bit count. Every final answer carries an integer witness and a
tree excluding half its gain when the depth is positive.
"""
from dataclasses import asdict
from fractions import Fraction as F
from math import factorial

from .incident import Hull, Prepared, determinant
from .prediction import dot
from .response_solver import axis, minimize, Exhausted
from .round_space import rays
from .two_attempts import Task, require


def volume(opt):
    """Return the exact inner volume in units of the integer chart."""
    directions = rays(opt)
    n = len(directions)
    size = F(determinant([v for _,_,_,v in directions]),factorial(n)*opt.denominator**n)
    for _,l,u,_ in directions:
        size *= u-l
    require(size>0,"empty inner hull")
    return size


def forecast(s,vol):
    """The smallest nonnegative b with 2**(s*b) * volume >= 1."""
    require(s>=1 and vol>0, "nonpositive size or volume")
    a,b = vol.numerator,vol.denominator
    needed = max(0,b.bit_length()-a.bit_length())
    needed += int((a<<needed)<b)
    return (needed+s-1)//s


def fresh_work():
    return dict(continuous=0,pivots=0,branches=0,fixed_children=0,integer_witnesses=0)


def decide(opt,root,bits,work,cap):
    """One exact feasibility decision using the same pivots as response_solver.

    Return either an integer witness or the disjoint lower certificate.
    The real reference has gain one and scales homogeneously. All recursive
    solves use the requested gain.
    """
    spec = opt.spec
    gain = 1<<bits
    bound = gain*opt.limit
    def search(result,offset,fixed,initial=False):
        f = result.face
        values = [x*(gain if initial else 1) for x in result.coords]
        label = axis(f,values,spec.weights,result.dual)
        if label is None:
            coords = fixed.copy()
            for j,v in zip(f.free,values,strict=True):
                coords[j] = v//f.D
            x = spec.construct(coords,gain)
            require(spec.test(x,gain)<=bound,"bad integral solution")
            work["integer_witnesses"] += 1
            return x,None
        work["branches"] += 1
        first = values[f.free.index(label)]//f.D
        face = f.fix(label)
        col = spec.columns[label]
        cuts = []
        children = {}
        for sign,origin in ((-1,first),(1,first+1)):
            v = origin
            while True:
                if work["continuous"]>=cap:
                    raise Exhausted
                new = [b+v*d for b,d in zip(offset,col,strict=True)]
                fit = minimize(new,spec.weights,face)
                work["continuous"] += 1
                work["pivots"] += fit.pivots
                work["fixed_children"] += int(not face.free)
                if fit.norm>bound*fit.face.D:
                    require(sign*dot(fit.dual,col)>0,"incorrect outward cut")
                    cuts.append([fit.face.D,*fit.dual])
                    break
                fixed[label] = v
                found,subtree = search(fit,new,fixed)
                if found is not None:
                    return found,None
                children[v] = subtree
                v += sign
        return None,[label,*cuts,[children[u] for u in sorted(children)]]
    return search(root,[v*gain for v in spec.base],[None]*spec.size,True)


def certificate(opt,depth,numerator,lower):
    require((depth==0)==(lower is None),"needs the previous-depth exclusion")
    require(opt.spec.test(numerator,1<<depth)<=opt.limit*(1<<depth),"failed final check")
    def ratios(row):
        return [str(F(u,opt.denominator)) for u in row]
    return dict(spec=asdict(opt.spec),bits=depth,x=numerator,real=str(opt.real),tree=lower,
                inactive=[j for j,_ in opt.directions],row=ratios(opt.row),dual=ratios(opt.dual))


def attempts(task,policy):
    return [dict(path=entry.path,coords=entry.coords,cost=entry.cost,success=entry.success,
                 excess=str(entry.loss)) for entry in task.propose(policy)]


def search(opt,root,policy=None,*,cap=20000,max_depth=80,start=None,share=True):
    """Spend at most two proposals once. Continue exactly toward the boundary.

    The policy never receives a reference witness. The optional start is
    for controls, including a conventional ascending search from depth zero.
    """
    shared = Hull.make(opt) if share and start is None else None
    if start is None:
        size = shared.volume if shared is not None else volume(opt)
        guess = min(max_depth,forecast(opt.spec.size,size))
    else:
        require(type(start) is int and 0<=start<=max_depth,"starting depth")
        size = None
        guess = start
    work = fresh_work()
    history = []
    trials = []
    nodes = 0
    first = None
    if policy is not None:
        task = Task(opt,guess) if shared is None else Prepared(opt,guess,shared)
        trials = attempts(task,policy)
        nodes = len(task.nodes)
        if trials[-1]["success"]:
            first = task.log[trials[-1]["path"]].row
    def exact(depth):
        x,tree = decide(opt,root,depth,work,cap)
        history.append(dict(bits=depth,found=x is not None,**work))
        return x,tree
    def report(status,proof=None):
        return dict(status=status,volume=str(size) if size is not None else None,guess=guess,
                    attempts=trials,nodes=nodes,history=history,work=work,proof=proof,
                    from_policy=bool(proof and first is not None and proof["bits"]==guess))
    try:
        x,lower = (first,None) if first is not None else exact(guess)
        depth = guess
        if x is None:
            while x is None and depth<max_depth:
                depth += 1
                x,witness = exact(depth)
                if x is None:
                    lower = witness
            if x is None:
                return report("precision")
        else:
            while depth>0:
                previous,lower = exact(depth-1)
                if previous is None:
                    break
                depth -= 1
                x = previous
        return report("success",certificate(opt,depth,x,lower))
    except Exhausted:
        return report("cap")


def prepare_problem(spec):
    """Find the real optimum and simplex. No integer answer is consumed."""
    from .prediction import Prediction
    from .response_solver import real
    from .round_space import Request
    from .correction_proofs import polynomial
    if spec["family"] in ("heat","aperture"):
        from .fields import Field
        return real(Field.parse(spec))
    if spec["family"] in ("cycle","surface"):
        return real(Prediction.parse(spec))
    return polynomial(Request.parse(spec))


def main():
    import argparse
    import json
    from pathlib import Path
    from .scan_search import read,save
    from .two_attempts import Policy, START
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,help="JSON with a spec and optional readings")
    p.add_argument("--method",choices=("learned","initial","volume","ascending"),default="learned")
    p.add_argument("--model",type=Path,default=Path(__file__).resolve().parents[1]/"model"/"correction.json")
    p.add_argument("--proof",type=Path)
    p.add_argument("--report",type=Path)
    p.add_argument("--cap",type=int,default=20000)
    args = p.parse_args()
    try:
        item = read(args.input)
        opt,root = prepare_problem(item["spec"])
        actor = (Policy.load(read(args.model)) if args.method=="learned" else
                 START if args.method=="initial" else None)
        log = search(opt,root,actor,cap=args.cap,start=0 if args.method=="ascending" else None)
        proof = log.pop("proof")
        log.update(method=args.method,initial_pivots=root.pivots)
        if proof is not None:
            log.update(bits=proof["bits"],numerator=proof["x"],denominator=1<<proof["bits"],
                       price=opt.spec.norm(proof["x"]),real=proof["real"])
            if "readings" in item:
                log["value"] = str(dot(proof["x"],map(F,item["readings"]))/log["denominator"])
        outputs = [(args.report,log),(args.proof,proof)]
        if all(f is not None for f,v in outputs):
            require(outputs[0][0].resolve()!=outputs[1][0].resolve(),"use distinct output files")
        for file,data in outputs:
            if file and file.exists():
                require(data is not None and file.read_bytes()==(json.dumps(data,separators=(",",":"),
                        sort_keys=True)+"\n").encode(),"existing output differs")
        for file,data in outputs:
            if file and data is not None:
                file.parent.mkdir(exist_ok=True,parents=True)
                save(file,data)
        print(json.dumps(log,indent=2))
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as error:
        p.error(str(error))
    if proof is None:
        p.exit(3,"Search limit reached. No proof produced.\n")


if __name__=="__main__":
    main()
