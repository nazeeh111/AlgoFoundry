"""Independent completeness and lower-bound checks for the signed comparison trees.

No decision tree synthesis or deployment module is imported. Count the faces
of the arrangement, validate an example in every face, then solve a game
where an adversary chooses a response after every allowed question.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.routed import check, difference, pack
from verification.routed_stream import lines, comparisons
from verification.routed_replay import load_bytes, alphabet

PATH = Path("results/routed/signs.json")


def cases(model, log, report):
    planes, rows = report["planes"], report["examples"]
    # Independent line list from *differences* of the 27 possible partial sums.
    patterns = list(lines())
    check(len(planes) == len({tuple(p) for p in planes}) == 30, "plane count")
    from verification.routed_stream import primitive
    sums = list(product([-1,0,1], repeat=3))
    normals = set()
    for x,y in combinations(sums,2):
        v = tuple(i-j for i,j in zip(x,y))
        if min(v) < 0 < max(v):
            normals.add(primitive(v))
    check([list(q) for q in sorted(normals)] == planes, "illegal comparison")

    def signs(point):
        return tuple((a>0)-(a<0) for a in (sum(x*y for x,y in zip(p,point)) for p in planes))

    # In the open positive simplex, a new line crossing r previous
    # distinct interior vertices adds r+1 regions. A point of multiplicity
    # h contributes h-1 crossings overall. It cuts h line segments.
    degrees = [signs(q).count(0) for q in patterns]
    crossing = [n for n in degrees if n >= 2]
    counts = (1+len(planes)+sum(n-1 for n in crossing),
              len(planes)+sum(crossing), len(crossing))
    check(counts == (156,237,82), "arrangement")
    check(len(rows) == sum(counts) and all(len(r)==3 and all(type(t) is int and t>0 for t in r)
                                         for r in rows), "nonpositive example")
    words = [signs(t) for t in rows]
    check(len(set(words)) == len(words), "duplicated face")
    check(tuple(sum(min(s.count(0),2)==i for s in words) for i in range(3)) == counts, "face counts")
    directions, groups, _ = alphabet(model,log)
    all_targets = [frozenset(directions[i] for i in g) for g in groups] + [frozenset()]
    outcomes = [all_targets.index({difference(x,y,31)[:5] for x,y in comparisons(v)}) for v in rows]
    check(outcomes == report["classes"], "incorrect comparison sets")
    print("Exact cover of open cells, segments and points", counts)
    return words, outcomes


def check_graph(graph, words, outcomes, planes, table, expected):
    nodes, roots = graph["nodes"], graph["roots"]
    check(len(roots) == len(table) == 117 and len(nodes) == 3934, "graph dimensions")
    parsed = []
    for i,item in enumerate(nodes):
        check(len(item)==6 and all(type(v) is int for v in item), "node format")
        check(item[:3] in planes and all(-1 <= child < i+117 for child in item[3:]), "illegal node")
        parsed.append((planes.index(item[:3]), item[3:]))
    visited = set()
    costs = []
    for mode, root in enumerate([graph["column"], *roots]):
        peak = 0
        check(type(root) is int and 0 <= root < len(nodes)+117, "bad root")
        for seq, key in zip(words, outcomes, strict=True):
            node = root
            cost = 0
            while node >= 117:
                visited.add(node)
                j,ch = parsed[node-117]
                node = ch[seq[j]+1]
                cost += 1
            target = -1 if key==25 else (key if mode==0 else table[mode-1][key])
            check(node == target, ("wrong leaf",mode,key))
            peak = max(peak, cost)
        costs.append(peak)
    check(costs == expected["column"] + expected["weights_state"], "path length")
    check(len(visited) == len(nodes), "unreachable decision")
    print("Executed", len(words)*len(costs), "paths covering all nodes")


def adversary(words, outcomes, machines, report):
    """Compute the set of impossible objectives after a given number of tests.

    At zero budget the adversary needs two inputs with different required
    answers. At positive budget every allowed test must have some branch
    preserving a losing position. Distinct objectives can use different
    adversarial branches. A bit in a result indexes one objective.
    """
    blocks = {"column": [tuple(range(26))]}
    for name,policy in machines.items():
        rows = policy["transitions"]
        blocks[name+"_state"] = [(*row,None) for row in rows]
        blocks[name+"_display"] = [tuple(policy["outputs"][j] for j in row)+(None,) for row in rows]
    verify_depths(words, outcomes, blocks, report, promised=True)


def verify_depths(words, outcomes, blocks, report, *, promised=False):
    objectives = [row for key in sorted(blocks) for row in blocks[key]]
    all_cases = (1 << len(words))-1
    outcomes_masks = [sum(1 << i for i,x in enumerate(outcomes) if x==v) for v in range(26)]
    different = [[sum(1 << i for i,row in enumerate(objectives) if row[a] != row[b])
                  for b in range(26)] for a in range(26)]
    branches = []
    for column in reversed(list(zip(*words))):
        segs = [sum(1 << i for i,x in enumerate(column) if x == code) for code in (1,-1,0)]
        branches.append(sorted(segs,key=int.bit_count,reverse=True))

    @lru_cache(None)
    def variable(subset):
        if not subset:
            return 0
        # Choose one possible answer and mark all objectives where
        # another represented task would produce a different label.
        first = outcomes[subset.bit_length()-1]
        marked = 0
        for i,mask in enumerate(outcomes_masks):
            if mask & subset:
                marked |= different[first][i]
        return marked

    @lru_cache(None)
    def losing(subset, budget):
        result = variable(subset)
        if budget == 0 or not result:
            return result
        for segs in branches:
            if any(not subset & ~q for q in segs):
                continue
            can_hide = 0
            for q in segs:
                can_hide |= losing(subset & q, budget-1)
                if (result & can_hide) == result:
                    break
            result &= can_hide
            if not result:
                return 0
        return result

    selections = [("strict",all_cases)]
    if promised:
        selections.append(("promised", all_cases & ~outcomes_masks[25]))
    for claim, population in selections:
        expected = [c for key in sorted(blocks) for c in report[claim][key]]
        check(set(report[claim]) == set(blocks) and all(len(report[claim][k]) == len(blocks[k])
              for k in blocks) and all(type(c) is int and 0 <= c <= 7 for c in expected), "depth shape")
        for d in range(8):
            mask = sum(1 << i for i,c in enumerate(expected) if c > d)
            check(losing(population,d) == mask, ("minimax contradiction",claim,d))
        print("Verified depth bounds", claim, len(expected), "objectives")
    variable.cache_clear()
    losing.cache_clear()


def transitions(report, machines):
    """Check costs on every directed edge. No distribution or independence assumption."""
    for mode in ("strict","promised"):
        for name, policy in machines.items():
            rows = policy["transitions"]
            for label in ("state","display"):
                depths = report[mode][name+"_"+label]
                changes = [depths[i]-depths[j] for i,row in enumerate(rows) for j in row]
                rise = sum(c<0 for c in changes)
                drop = sum(c>0 for c in changes)
                if label=="state":
                    check(not rise and drop>0, "successor depth increased")
                else:
                    check(rise>0, "missing increase in output-only depth")
                if name == "weights" and mode == "strict":
                    check((rise,drop) == ((0,1101) if label=="state" else (32,875)), "wrong comparison")
                print(mode,name,label,"down, same, up",drop,changes.count(0),rise)
    actual = machines["weights"]["transitions"]
    check(sum(len(set(actual[j])) > len(set(row)) for row in actual for j in row)==0,
          "changed successor counts")
    # A pair once merged by the update need not stay merged at a new state.
    lost = [(i,j) for i,row in enumerate(actual) for j in set(row)
            if any(row[a] == row[b] and actual[j][a] != actual[j][b]
                   for a,b in combinations(range(25),2))]
    check(len(lost) == 28, "input partition control")


def verify(graph,report):
    model, log = load_bytes()
    machines = model["machines"]
    words, outcomes = cases(model,log,report)
    check_graph(graph,words,outcomes,report["planes"],machines["weights"]["transitions"],report["strict"])
    adversary(words,outcomes,machines,report)
    transitions(report,machines)


if __name__ == "__main__":
    raw = Path("model/routed-signs.json").read_bytes()
    check(sha256(raw).hexdigest()=="72835fbbe3ab73fa2194c50b907f28f092eb95ce5211fd895fc52b81d522fef0",
          "unexpected compiled graph")
    graph,report = json.loads(raw),json.loads(PATH.read_bytes())
    check(pack(graph)==raw and pack(report)==PATH.read_bytes(),"serialization")
    verify(graph,report)
