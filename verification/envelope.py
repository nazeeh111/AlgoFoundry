"""Standalone rational audit of sufficient gains. No imports from the designer.

With a file, verify the filter and its guarantee. With --folder, also
check the optimum of the rectangular relaxation and the panel inputs.
"""
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from math import comb,lcm,prod,isfinite
from pathlib import Path
from statistics import median
import argparse
import json
import runpy

HERE=Path(__file__).resolve().parent
proof=runpy.run_path(str(HERE/"round_proof.py"))
check,dot=proof["check"],proof["dot"]
linear=runpy.run_path(str(HERE/"round_obstruction.py"))["linear"]
RULES=("box","first","cheap","savings","ratio","largest","late","optimal")
CUBES=("ordinary","box","savings","optimal")
METHODS=(*RULES,"ordinary","every",*("cube-"+i for i in CUBES))


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def q(v):
    return list(map(F,v))


def least(a,x,power=1):
    check(type(a) is int and a>=0 and x>0 and 1<<(power*a)>=x and
          (a==0 or 1<<(power*(a-1))<x),"wrong sufficient depth")


def bareiss(a):
    """Compute a minor directly by elimination. Singular minors are legal."""
    if not a:
        return 1
    a=[list(row) for row in a]
    sign=previous=1
    for i in range(len(a)-1):
        r=next((r for r in range(i,len(a)) if a[r][i]),None)
        if r is None:
            return 0
        if r!=i:
            sign=-sign
            a[i],a[r]=a[r],a[i]
        pivot=a[i][i]
        for h in range(i+1,len(a)):
            for j in range(i+1,len(a)):
                a[h][j],rem=divmod(a[h][j]*pivot-a[h][i]*a[i][j],previous)
                check(not rem,"nonintegral determinant step")
        previous=pivot
    return sign*a[-1][-1]


def optimum(A,weights):
    """Forward recursion. Evaluate each subdeterminant from its own matrix."""
    s=len(A)
    all_ids=tuple(range(s))
    scale=lcm(*(v.denominator for v in weights))
    prices=[int(v*scale) for v in weights]
    @lru_cache(None)
    def minor(rows,cols):
        return abs(bareiss([[A[i][j] for j in cols] for i in rows]))
    values={all_ids:F(0)}
    directions=0
    for r in reversed(range(1,s+1)):
        for cols in combinations(all_ids,r):
            targets=[tuple(j for j in cols if j!=i) for i in cols]
            choices=[None]*r
            for zeros in combinations(all_ids,r-1):
                num=sum(prices[i]*minor(tuple(sorted((*zeros,i))),cols)
                        for i in all_ids if i not in zeros)
                for k,target in enumerate(targets):
                    den=minor(zeros,target)
                    if den:
                        directions+=1
                        old=choices[k]
                        if old is None or num*old[1]<old[0]*den:
                            choices[k]=(num,den)
            for target,(num,den) in zip(targets,choices):
                cost=values[cols]+F(num,scale*den)
                if target not in values or cost<values[target]:
                    values[target]=cost
    lower=prod(weights)*s**s*abs(bareiss(A))
    count=minor.cache_info().currsize
    check(count==comb(2*s,s) and lower<=values[()]**s,"minor table or lower bound")
    return values[()],dict(lower_power=str(lower),entries=count,directions=directions)


class Geometry:
    def __init__(self,g):
        spec=g["spec"]
        self.points,self.goal=proof["response"](spec)
        self.columns=cols=proof["chart"](spec)
        self.H=list(zip(*cols))
        self.base=proof["origin"](self.points,self.goal,1)
        self.s=s=len(cols)
        self.w=w=spec["noise"] or [1]*len(self.base)
        check(len(w)==len(self.points) and all(type(t) is int and t>0 for t in w),"weights")
        self.row=x=q(g["row"])
        dual=q(g["dual"])
        self.R=F(g["real"])
        self.cap=self.R*(1+F(spec["tolerance"]))
        proof["legal"](x,self.points,self.goal,1)
        for c in cols:
            proof["legal"](c,self.points,[0]*len(self.goal),1)
            check(dot(dual,c)==0,"invalid dual")
        check(all(abs(u)<=v for u,v in zip(dual,w,strict=True)) and
              dot(dual,x)==dot(w,map(abs,x))==self.R and 0<self.R<self.cap,"real optimum")
        self.unused=J=[i for i,y in enumerate(x) if not y]
        check(len(J)==s,"wrong interpolation support")
        self.A=A=[self.H[i] for i in J]
        self.center=linear(A,[-self.base[i] for i in J])
        check([dot(u,self.center)+a for u,a in zip(self.H,self.base)]==x,"wrong optimum chart")
        self.a,self.b=a,b=q(g["negative"]),q(g["positive"])
        check(len(a)==len(b)==s and min(a+b)>0,"radii")
        self.p=[1/(u+v) for u,v in zip(a,b)]
        self.rays=[]
        for j in range(s):
            u=linear(A,[int(i==j) for i in range(s)])
            for t in (-a[j],b[j]):
                step=[t*c for c in u]
                check(sum(wi*abs(y+dot(h,step)) for wi,y,h in zip(w,x,self.H))==self.cap,
                      "wrong boundary")
                self.rays.append(step)

    def signal(self,item,v,C):
        check(len(v)==self.s and all(x==int(x) for x in v),"nonintegral coordinates")
        check(all(type(x) is int for x in item["coords"]) and list(item["coords"])==v,
              "coordinate record")
        x=[C*c+int(dot(h,v)) for h,c in zip(self.H,self.base)]
        check(all(type(x) is int for x in item["x"]) and list(item["x"])==x,"signal record")
        proof["legal"](x,self.points,self.goal,C)
        n=dot(self.w,map(abs,x))
        check(type(item["cost"]) is int and n==item["cost"] and item["success"] is (n<=C*self.cap),
              "signal test")

    def order(self,item):
        v=item["order"]
        check(all(type(i) is int for i in v) and sorted(v)==list(range(self.s)),"order")
        return v

    def every(self,item):
        # Moment matrix from incident simplices. Invert by Gauss-Jordan and
        # project on all previous assignments together at each new pivot.
        s=self.s
        m=[sum(z)/(s+1) for z in zip(*self.rays)]
        V=[[(sum(x[i]*x[j] for x in self.rays)/(s+1)-m[i]*m[j])/(s+2)
            for j in range(s)] for i in range(s)]
        trace=sum(linear(V,[int(i==j) for i in range(s)])[j] for j in range(s))
        required=s*trace/(4*(s+2))
        check(F(item["squared"])==required,"inverse covariance trace")
        least(item["bits"],required,2)
        C=1<<item["bits"]
        mean=[C*(a+b) for a,b in zip(self.center,m)]
        v=[None]*s
        chosen=[]
        for i in self.order(item):
            coeff=linear([[V[j][k] for k in chosen] for j in chosen],[V[i][j] for j in chosen])
            v[i]=round(mean[i]+dot(coeff,[v[j]-mean[j] for j in chosen]))
            chosen.append(i)
        self.signal(item,v,C)

    def cube(self,item,shift,lifts,upper):
        # Rebuild the two signs of each rounding error from scratch at every
        # corner. Integer scaling keeps the many sign tests inexpensive.
        bits=item["bits"]
        check(type(bits) is int and 0<=bits<=upper,"cube depth")
        failures=item["failed_corners"]
        check(len(failures)==bits and all(type(m) is int and 0<=m<1<<self.s for m in failures),
              "corner witnesses")
        core=[dot(u,shift) for u in self.H]
        dirs=[[dot(u,l)/2 for l in lifts] for u in self.H]
        d=lcm(self.cap.denominator,*(x.denominator for x in core+self.row),
              *(z.denominator for x in dirs for z in x))
        base=[int(v*d) for v in self.row]
        step=[[int(v*d) for v in col] for col in dirs]
        bias=[int(v*d) for v in core]
        cap=int(self.cap*d)
        def fits(mask,k):
            signs=[1 if mask&(1<<i) else -1 for i in range(self.s)]
            return sum(w*abs((b<<k)+z+dot(t,signs)) for w,b,z,t in
                       zip(self.w,base,bias,step))<=cap<<k
        check(all(not fits(u,k) for k,u in enumerate(failures)),"nonviolating corner")
        check(all(fits(mask,bits) for mask in range(1<<self.s)),"cube violation")

    def plan(self,item,tight=None,target=None):
        s=self.s
        order=self.order(item)
        lifts=[q(v) for v in item["lifts"]]
        check(len(lifts)==s and all(len(v)==s for v in lifts),"matrix shape")
        for k,(j,v) in enumerate(zip(order,lifts)):
            check(v[j]==1 and not any(v[i] for i in order[:k]),"noncausal feedback")
        d=[sum(abs(dot(h,v)) for v in lifts)/2 for h in self.A]
        B=2*dot(d,self.p)
        check(q(item["radii"])==d and F(item["required"])==B,"interval guarantee")
        if item["translated"] is True:
            z=[t*(b-a)/(b+a) for t,a,b in zip(d,self.a,self.b)]
            shift=linear(self.A,z)
            check(sum(max((t+y)/b,(t-y)/a) for t,a,b,y in zip(d,self.a,self.b,z))==B,
                  "unbalanced shift")
            bound=B
        else:
            check(item["translated"] is False and
                  all(v==[int(i==j) for i in range(s)] for j,v in zip(order,lifts)),
                  "triangle guarantee requires ordinary rounding")
            bound=sum(dot(self.w,map(abs,h)) for h in self.columns)/(2*(self.cap-self.R))
            check(F(item["triangle"])==bound,"triangle bound")
            shift=[F(0)]*s
        if "failed_corners" in item:
            maximum=0
            while (1<<maximum)<bound:
                maximum+=1
            self.cube(item,shift,lifts,maximum)
        else:
            least(item["bits"],bound)
        def perform(result,k):
            C=1<<k
            u=[C*x+y for x,y in zip(self.center,shift)]
            for j,v in zip(order,lifts):
                e=round(u[j])-u[j]
                u=[x+t*e for x,t in zip(u,v)]
            self.signal(result,u,C)
        perform(item,item["bits"])
        if tight is not None:
            perform(tight,target)
        return B


def verify(document,full=False):
    g=Geometry(document["geometry"])
    answers=document["methods"]
    check(answers,"no designs")
    costs={}
    target=document.get("minimum")
    tight=document.get("tight",{})
    if full:
        check(set(answers)==set(METHODS) and set(tight)==(set(RULES) if target is not None else set()),
              "method list")
    for name,entry in answers.items():
        if name=="every":
            g.every(entry)
        else:
            costs[name]=g.plan(entry,tight.get(name),target)
        check(entry["success"] is True and (target is None or entry["bits"]>=target),
              "invalid sufficient formula")
    if full:
        best,data=optimum(g.A,g.p)
        check(costs["optimal"]==best==min(costs.values()) and data==document["table"],
              "wrong optimum")
        for name in CUBES:
            a,b=answers[name],answers["cube-"+name]
            check(all(a[k]==b[k] for k in ("order","lifts","radii","required","translated"))
                  and b["bits"]<=a["bits"] and "failed_corners" in b,"different cube design")
        for name in RULES+("ordinary",):
            entry=answers[name]
            check("failed_corners" not in entry and entry["translated"]==(name!="ordinary"),
                  "changed guarantee")
        check(answers["box"]["lifts"]==answers["ordinary"]["lifts"],"changed direct rounding")
    return len(answers)


@lru_cache(None)
def previous_checker():
    return runpy.run_path(str(HERE/"noise.py"))["certificate"]


def reference(root,key):
    head=key.split("-")[0]
    filename=key+".json"
    if head in ("change","missing"):
        path=root/"round-panel"/filename
        row=read(path)
        doc=row["threshold"]["proof"]
        check(row["key"]==key and row["spec"]["family"]==head,"case identity")
        if doc is not None:
            proof["verify"](doc)
            check(row["spec"]==doc["spec"] and row["real"]==doc["real"] and
                  row["threshold"]["bits"]==doc["bits"],"reference proof")
        else:
            check(row["threshold"]["bits"] is None,"unverified reference")
        return path,row["spec"],row["real"],row["threshold"]["bits"]
    path=root/("short-proofs" if head=="derivative" else "section-proofs")/filename
    old=read(path)
    previous_checker()(old)
    check(old["future"]==dict(derivative=[],forecast=[1],block=[1,2,3])[head],"future sample")
    return path,dict(family=head,k=old["k"],size=old["n"]-old["k"],lag=0,
                     noise=old["noise"],tolerance=old["tolerance"]),old["real"],old["bits"]


def summarize(rows):
    z=[r for r,c in rows if r["minimum"] is not None]
    report=dict(count=len(rows),resolved=len(z),minimum=sum(r["minimum"] for r in z),methods={},
                vertices=sum(4*(1<<r["geometry"]["spec"]["size"]) for r,c in rows))
    def a(r,name):
        return r["methods"][name]["bits"]
    for name in METHODS:
        gap=[a(r,name)-r["minimum"] for r in z]
        entry=dict(bits=sum(a(r,name) for r in z),exact=gap.count(0),maximum=max(gap,default=None),
                   spectrum={str(d):gap.count(d) for d in sorted(set(gap))})
        if name in RULES:
            entry.update(near=sum(a(r,name)==a(r,"optimal") for r in z),
                         equal=sum(r["methods"][name]["required"]==
                                   r["methods"]["optimal"]["required"] for r in z),
                         tight=sum(r["tight"][name]["success"] for r in z))
        report["methods"][name]=entry
    def pair(lhs,rhs):
        x=[a(r,lhs)-a(r,rhs) for r in z]
        return dict(saves=sum(v<0 for v in x),ties=x.count(0),losses=sum(v>0 for v in x),
                    largest_saving=-min([0]+x),largest_loss=max([0]+x))
    report["pairs"]={f"{i}/{j}":pair(i,j) for i,j in (
        ("optimal","ordinary"),("savings","ordinary"),("savings","optimal"),
        ("cube-optimal","optimal"),("cube-ordinary","ordinary"),
        ("cube-savings","cube-ordinary"),("cube-optimal","cube-ordinary"),
        ("cube-savings","cube-optimal"),("every","ordinary"))}
    if rows and rows[0][1]:
        clock={}
        for k in rows[0][1]:
            timer=[c[k]["cpu"] for r,c in rows]
            clock[k]=dict(median_cpu=median(timer),total_cpu=sum(timer),
                          total_wall=sum(c[k]["wall"] for r,c in rows))
        report["timing"]=clock
    return report


def run(root,folder,out,cost):
    meta=read(folder/"inputs.json")
    for path,value in meta["sources"].items():
        check(digest(Path(path))==value,"different source")
    earlier=meta["earlier"]
    paths=[p.stem for p in folder.glob("*.json") if p.stem!="inputs"]
    check(set(paths)==set(meta["inputs"]) and len(paths)==(80 if earlier else 290),"case inventory")
    if cost:
        check(read(cost/"inputs.json")==meta,"stale clocks")
    rows=[]
    count=0
    for key in sorted(paths):
        path,spec,R,a=reference(root,key)
        check(digest(path)==meta["inputs"][key],"different reference")
        record=folder/(key+".json")
        doc=read(record)
        check(doc["key"]==key and doc["geometry"]["spec"]==spec and
              F(doc["geometry"]["real"])==F(R) and doc["minimum"]==a,"different comparison")
        count+=verify(doc,True)
        times=None
        if cost:
            price=read(cost/record.name)
            times=price["times"]
            check(price["digest"]==digest(record) and all(isfinite(x) and x>=0
                  for row in times.values() for x in (row["cpu"],row["wall"])),"clock record")
        rows.append((doc,times))
        if len(rows)%20==0:
            print(len(rows),key,count,flush=True)
    report={"guarantees":count,"all":summarize(rows)}
    for tag in ("derivative","forecast","block","change","missing","old","new",4,5,6,7,8):
        def include(row):
            spec=row[0]["geometry"]["spec"]
            newer=spec["family"] in ("change","missing")
            return tag in (spec["family"],spec["size"],"new" if newer else "old")
        subset=[r for r in rows if include(r)]
        if subset:
            report[str(tag)]=summarize(subset)
    raw=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    if out.exists():
        check(out.read_bytes()==raw,"different report")
    else:
        with out.open("xb") as stream:
            stream.write(raw)
    print(count,"sufficient gains verified on",len(rows),"grids")


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("files",type=Path,nargs="*")
    arg.add_argument("--root",type=Path,default=Path("results"))
    arg.add_argument("--folder",type=Path)
    arg.add_argument("--out",type=Path)
    arg.add_argument("--cost",type=Path)
    args=arg.parse_args()
    if args.folder:
        check(not args.files and args.out,"panel requires --out and no files")
        run(args.root,args.folder,args.out,args.cost)
    else:
        check(args.files and not args.out and not args.cost,"provide a certificate")
        for path in args.files:
            data=read(path)
            print(path.name,verify(data),"guarantees verified")
