"""Check a change of basis for every learned map, with rational arithmetic.

Uses no model, learning or generation code. The reference coordinates have
a separate derivation from connected subtrees or sums of distances.
"""
from fractions import Fraction as Q
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from math import prod
import json
import sys


def check(flag,reason):
    if not flag:
        raise ValueError(reason)


def read(path):
    return json.loads(Path(path).read_bytes())


def exact(o):
    if isinstance(o,list):
        return tuple(map(exact,o))
    check(type(o) in (str,int),"malformed exact number")
    return Q(o)


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def determinant(columns):
    answer=0
    n=len(columns)
    for order in permutations(range(n)):
        inv=sum(order[i]<order[j] for i in range(n) for j in range(i))
        answer+=(-1)**inv*prod(columns[i][j] for i,j in enumerate(order))
    return answer


def reference(key,mix):
    # For a tree, coordinates are one, excess over the single vertex score,
    # and the open rooted contribution. A disconnected score has only the
    # middle coordinate. The distance case needs two open coordinates.
    if key=="distance":
        def join(x,y):
            a,b,c,d=x
            i,j,k,l=y
            return a*i,b*i+a*j+c*l+d*k,c*i+a*k,d*i+a*l
        def edge(x,mark=False):
            a,b,c,d=x
            return (0 if mark else a),(0 if mark else b)+a+c+d,a+c,a+c+d
        return (1,0,0,0),(0,1,0,0),join,edge,lambda x:x[1]
    p=Q(2,3)
    q=Q(3,4)
    a,t,d,r,s={"matching":(0,1,-1,-1,-1),
               "reliability":(0,p,-p*p,-p,-p),
               "pairs":(0,q,q*q,q,0),"mixture":mix}[key]
    def join(x,y):
        i,j,k=x
        u,v,w=y
        return i*u,j*u+i*v+d*k*w,k*u+i*w+s*k*w
    def edge(x,mark=False):
        i,j,k=x
        return (0 if mark else i),t*i+d*k+(0 if mark else j+a*i),i+r*k
    return (1,0,0),(0,1,0),join,edge,lambda x:a*x[0]+x[1]


def coordinates(ref,shape):
    if shape=="+":
        return ref[1]
    one,_,join,edge,_=ref
    stack=[]
    result=None
    for t in shape:
        if t=="(":
            check(result is None,"multiple components")
            stack.append(one)
        else:
            check(t==")" and stack,"invalid shape")
            x=stack.pop()
            if stack:
                stack[-1]=join(stack[-1],edge(x))
            else:
                result=x
    check(result is not None and not stack,"open root")
    return result


def certify(params,labels,ref):
    n=params["rank"]
    one,_,join,edge,value=ref
    B=tuple(coordinates(ref,s) for s in labels)
    check(len(one)==len(B)==n and determinant(B)!=0,"coordinate map singular")
    arrays={k:exact(params[k]) for k in ("unit","read","up","mark","gram","product")}
    check(params["format"]=="af-glue-1" and determinant(arrays["gram"])!=0,"rank or format")
    def image(v):
        return tuple(dot(v,row) for row in zip(*B,strict=True))
    check(image(arrays["unit"])==one,"unit mismatch")
    for i,x in enumerate(B):
        check(arrays["read"][i]==value(x),"output functional")
        for field in ("up","mark"):
            col=tuple(r[i] for r in arrays[field])
            check(image(col)==edge(x,field=="mark"),"wrong operator "+field)
        for j,y in enumerate(B):
            col=tuple(m[i][j] for m in arrays["product"])
            check(image(col)==join(x,y),"wrong root product")
            check(arrays["gram"][i][j]==value(join(x,y)),"gluing form")
    return determinant(arrays["gram"])


def verify(root):
    for n in (2,3,4):
        eye=[[int(i==j) for j in range(n)] for i in range(n)]
        check(determinant(eye)==1,"identity determinant sign")
        eye[0],eye[1]=eye[1],eye[0]
        check(determinant(eye)==-1,"odd permutation determinant sign")
    meta=read(root/"summary.json")
    check(meta["plan"]=="583c347df69560fc726d109aaef52628873cce04","plan changed")
    check(meta["teacher_sha256"]==sha256(Path("model/second-edits.json").read_bytes()).hexdigest(),
          "prior changed")
    seed=sha256((meta["plan"]+"/rational-mixture").encode()).digest()
    mix=tuple(Q((1 if seed[2*i]%2 else -1)*(1+seed[2*i+1]%7),i+2) for i in range(5))
    check(mix==exact(meta["mixture"]),"coefficient draw")
    for task in ("matching","reliability","pairs","mixture","distance"):
        ref=reference(task,mix)
        data=read(root/(task+".json"))
        initial=data["fit"]
        check(initial==data["restart"],"cold refit differs")
        check([k["measurements"] for k in initial["updates"]]==[2,5],"sample trajectory")
        check(initial["model"]==initial["updates"][-1]["weights"],"export mismatch")
        ordinary=data["classical"]["history"]
        check(len(ordinary)==10 and len(data["classical"]["marked"])==6,"classical budgets")
        cases=[initial["history"],ordinary]
        if task=="distance":
            check(data["probe"]["predicted"]=="41/2" and data["probe"]["observed"]==20,
                  "missing path counterexample")
            selected=data["repair"]
            check(len(selected["history"])==19 and len(selected["updates"])==3,"expansion")
            cases.append(selected["history"])
        else:
            selected=initial
            certify(data["classical"]["model"],("()","(())","((()))"),ref)
        if task=="matching":
            check(selected["model"]==read(root/"selected.json")==read("model/interaction.json"),
                  "matching export")
        for caseset in cases:
            names=set()
            for row in caseset:
                check(row["tree"] not in names,"duplicate scalar query")
                names.add(row["tree"])
                check(ref[-1](coordinates(ref,row["tree"]))==Q(row["value"]),"incorrect scalar label")
        det=certify(selected["model"],selected["updates"][-1]["basis"],ref)
        expected={"matching":1,"reliability":Q(4,9),"pairs":-Q(9,16),
                  "mixture":-mix[2],"distance":1}
        check(det==expected[task],"analytic determinant")
        print(task,"rank",selected["model"]["rank"],"gluing determinant",det,"verified")
    print("Bilinearity and the verified basis equalities extend to arbitrary marked forests.")


if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/interaction"))
