"""A two-state program for deciding whether a proposed query is useful.

The only learned sensor is the earlier boundary program. The remaining
weights parameterize seven small categorical choices. No program table,
action outcomes, graph labels or committee state is needed for execution.
"""
from itertools import product
from pathlib import Path
import json
import math

from .boundary import MODEL, supported

WEIGHTS = MODEL.with_name("selector.json")
WIDTHS = (2, 6, 4, 2, 2, 2, 2)


def associative(table):
    def op(a,b):
        return table[a+b]
    return all(op(op(a,b),c) == op(a,op(b,c)) for a,b,c in product(range(2), repeat=3))


OPERATIONS = tuple(t for t in product(range(2), repeat=3) if associative(t))
UNARIES = tuple(product(range(2),repeat=2))


def decode(logits):
    if len(logits) != len(WIDTHS):
        raise ValueError("invalid parameter count")
    code = []
    for n, row in zip(WIDTHS, logits):
        if len(row) != n or any(type(x) not in (float,int) or not math.isfinite(x) for x in row):
            raise ValueError("bad logit")
        code.append(max(range(n),key=row.__getitem__))
    return tuple(code)


def load(path=WEIGHTS):
    item = json.loads(Path(path).read_bytes())
    code = decode(item["logits"])
    if item["code"] != list(code) or item["architecture"] != "AF-selector-1":
        raise ValueError("checkpoint decoding mismatch")
    return code


def observed(graph,model_path=MODEL):
    """Compile the selected closure, using a single pass per degree-two run."""
    if not supported(json.loads(Path(model_path).read_bytes())):
        raise ValueError("unexpected boundary observation")
    unseen = {v for v,row in enumerate(graph) if len(row)==2}
    marked = set()
    while unseen:
        u = unseen.pop()
        component = {u}
        outside = set()
        todo = [u]
        while todo:
            v = todo.pop()
            for i in graph[v]:
                if i in unseen:
                    component.add(i)
                    unseen.remove(i)
                    todo.append(i)
                elif i not in component:
                    outside.add(i)
        if len(outside)==1:
            marked.update(component)
    return marked


def prepare(graph, proposals):
    """Build a traversal schedule independent of outcomes and weights."""
    n = len(graph)
    if any(len(row)>4 or i in row or any(v<0 or v>=n or i not in graph[v] for v in row)
           for i,row in enumerate(graph)):
        raise ValueError("expected a simple subquartic graph")
    if not proposals or any(i<0 or i>=n or len(graph[i])!=2 for i in proposals):
        raise ValueError("expected nonempty degree-two proposals")
    marked = observed(graph)
    residual = {i: row-marked for i,row in enumerate(graph) if i not in marked}
    terminals = {i for i,ns in residual.items() if len(ns)<len(graph[i])}
    for v in terminals:
        if len(residual[v]) != 1 or len(graph[v]) != 3:
            raise ValueError("requires one link per terminal")
    # The classification guarantee for marked proposals uses odd cycles.
    # Detect even end cycles separately, without consulting the answers.
    count = 0
    for v in terminals:
        first = next(iter(graph[v] & marked))
        prev, at, length = v, first, 1
        while at != v:
            if at not in marked:
                raise ValueError("open terminal")
            prev, at = at, next(iter(graph[at]-{prev}))
            length += 1
        if not length%2:
            raise ValueError("terminal cycle must be odd")
        count += length-1
    if len(marked)!=count:
        raise ValueError("unaccounted terminal")
    parent, order = {}, []
    for v in residual:
        if v in parent:
            continue
        parent[v] = None
        todo = [v]
        while todo:
            u = todo.pop()
            order.append(u)
            for j in sorted(residual[u]):
                if parent[u]==j:
                    continue
                if j in parent:
                    raise ValueError("unmarked residual is cyclic")
                parent[j] = u
                todo.append(j)
    schedule = []
    ids = {}
    # One inward pass and one outward pass per component.
    inward = [(v,parent[v]) for v in reversed(order) if parent[v] is not None]
    for u,v in inward+[(t,s) for s,t in reversed(inward)]:
        sources = tuple(ids[x,u] for x in sorted(residual[u]-{v}))
        ids[u,v] = len(schedule)
        schedule.append((u in terminals, sources))
    ports = []
    for i in proposals:
        if i in marked:
            ports.append(None)
        else:
            ports.append(tuple(ids[u,i] for u in sorted(residual[i])))
    if any(a is not None and len(a)!=2 for a in ports):
        raise ValueError("probe must have two incoming bits")
    return schedule, ports


def messages(schedule, encoder):
    a,f,g = encoder
    op = OPERATIONS[f]
    unary = UNARIES[g]
    identity = next((x for x in (0,1) if op[x]==0 and op[x+1]==1),0)
    out = []
    for terminal, src in schedule:
        if terminal:
            out.append(a)
        else:
            z = out[src[0]] if src else identity
            for i in src[1:]:
                z = op[z+out[i]]
            out.append(unary[z])
    return out


def readout(bits,ports):
    return [3 if v is None else bits[v[0]]+bits[v[1]] for v in ports]


def classify(prepared, code):
    if len(code)!=len(WIDTHS) or any(not 0<=v<n for v,n in zip(code,WIDTHS)):
        raise ValueError("unknown message program")
    schedule, ports = prepared
    bits = messages(schedule,code[:3])
    return [code[3+i] for i in readout(bits,ports)]


def predict(graph, proposals, path=WEIGHTS):
    return classify(prepare(graph,proposals),load(path))
