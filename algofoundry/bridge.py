"""Constructive pullback of a scalar-filter discovery to an incidence matrix."""
from .matrix import Matrix, validate


def code(k, i):
    return (2*k*k+1)*i + i*i


def address(A):
    if any(x or y or z for _,_,x,y,z in A.edges):
        raise ValueError("zero-shift matrices only")
    stride = 2*code(A.n, A.n-1)+1
    return {code(A.n,c)+stride*code(A.m,r): (r,c) for r,c,*_ in A.edges}


def encode(A):
    taps = address(A)
    return Matrix(A.name+"-lift",1,1,tuple((0,0,k,0,0) for k in sorted(taps)))


def pullback(A, program):
    """Translate an arbitrary live legal scalar solution, including nested sums."""
    t = encode(A)
    validate(t, program)
    positions = address(A)
    # The leftmost leaf of a serialized subtree is always at its origin.
    # Two representative leaves suffice to distinguish row and column type.
    origin = {}
    shared = set()
    root,x,_,_ = program["out"][0]
    pending_visits = [(root, x)]
    while pending_visits:
        i, pos = pending_visits.pop()
        if not i:
            continue
        a,b,d,y,z = program["ops"][i-1]
        if y or z:
            raise ValueError("expected one-dimensional taps")
        if i in origin:
            shared.add(i)
        else:
            origin[i] = (positions[pos],positions[pos+d])
        pending_visits.extend([(a,pos),(b,pos+d)])
    ops, roots = [], {}
    output = [[] for _ in range(A.m)]
    pending = {}
    def reduce(terms):
        a = terms[0]
        for b in terms[1:]:
            ops.append([a,b,0,0,0])
            a = A.n+len(ops)-1
        return a
    for i in sorted(shared):
        left,right = origin[i]
        if left[0] == right[0]:
            a,b,*_ = program["ops"][i-1]
            roots[i] = reduce([roots[a] if a else left[1],roots[b] if b else right[1]])
        elif left[1] == right[1]:
            pending[i] = []
        else:
            raise ValueError("impure gate")
    pending_visits = [(root,x)]
    while pending_visits:
        i, pos = pending_visits.pop()
        r,c = positions[pos]
        if not i:
            output[r].append(c)
        elif i in roots:
            output[r].append(roots[i])
        elif i in pending:
            pending[i].append(c)
        else:
            a,b,d,_,_ = program["ops"][i-1]
            pending_visits.extend([(a,pos),(b,pos+d)])
    for i in sorted(pending, reverse=True):
        acc = reduce(pending[i])
        for j, label in zip(program["ops"][i-1][:2], origin[i]):
            if j:
                pending[j].append(acc)
            else:
                output[label[0]].append(acc)
    out = [[reduce(row),0,0,0] for row in output]
    result = dict(task=A.name,inputs=A.n,ops=ops,out=out)
    validate(A,result)
    live = len(origin)
    if len(ops) != live-A.m+1:
        raise ValueError("accounting failure")
    return result
