"""Independent diagnostics using direct refinement, exhaustive menu counts,
adversarial testing and a nonadaptive witness for each weight vector.
"""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.routed import check, pack
from verification.routed_replay import load_bytes, alphabet

ROOT = Path("results/routed")
EXTRA = ROOT/"probe-certificates.json"


def partitions(labels, moves, menu):
    """Return persistent indistinguishability classes for any subalphabet."""
    values = labels
    depth = [len(set(labels))]
    while True:
        names = {}
        colors = []
        for i,row in enumerate(moves):
            spec = (values[i], tuple(values[row[t]] for t in menu))
            colors.append(names.setdefault(spec, len(names)))
        if len(names) == depth[-1]:
            return depth, colors
        depth.append(len(names))
        values = colors


def family(labels, moves, summary):
    """Independently reconstruct the local choices that cannot be omitted."""
    pending = set(range(len(labels)))
    height = 0
    while pending:
        sinks = {i for i in pending if not ((set(moves[i])-{i}) & pending)}
        check(sinks, "nontrivial cycle in quotient")
        pending -= sinks
        if pending:
            height += 1
    check(height == summary["height"] == 10, "height")
    needs = {}
    for i,j in combinations(range(len(labels)),2):
        if labels[i] != labels[j]:
            continue
        options = tuple(k for k in range(25) if moves[i][k] != moves[j][k]
                        and {moves[i][k],moves[j][k]} != {i,j})
        needs.setdefault(options, (i,j))
    necessary = sorted((k for k in needs if not any(set(f)<set(k) for f in needs)),
                       key=lambda v:(len(v),v))
    check(pack(necessary) == pack(summary["conditions"]) and len(necessary) == 6, "obligations")
    # Any minimal menu can select one witness per obligation with no other tasks.
    choices = {frozenset(seq) for seq in product(*necessary)}
    minimal = sorted((tuple(sorted(s)) for s in choices if not any(q < s for q in choices)),
                     key=lambda x:(len(x),x))
    check(pack(minimal) == pack(summary["minimal"]), "minimal menus")
    check(Counter(map(len,minimal)) == {4:6, 5:27, 6:12}, "menu counts")
    check(all(partitions(labels,moves,k)[0][-1] == 117 for k in minimal), "missing coverage")
    for k in minimal:
        for drop in k:
            check(partitions(labels,moves,[i for i in k if i != drop])[0][-1] < 117,
                  "unneeded probe")
    probes = [list(needs[k]) for k in necessary]
    return necessary, minimal, probes


def prices(labels, moves, groups, menu, top):
    """An adversary can preserve two explanations after every experiment.

    A belief lists (original state, current state) pairs. Reset is available
    for free, including after an irreversible merge. The recursion considers
    each next task and every observation a teacher could legally return.
    """
    @lru_cache(None)
    def can_hide(belief, budget):
        if len(belief) == 1:
            return False
        if budget == 0:
            return True
        for k in menu:
            for reset in (False, True):
                reports = {}
                for i,j in belief:
                    after = moves[i if reset else j][k]
                    reports.setdefault(labels[after], []).append((i,after))
                if not any(can_hide(tuple(b), budget-1) for b in reports.values()):
                    return False
        return True

    def price(group):
        start = tuple((s,s) for s in group)
        return next((n for n in range(top+1) if not can_hide(start,n)),top+1)
    result = [price(g) for g in groups]
    can_hide.cache_clear()
    return result


def verify_tree(policy, labels, moves, menu, groups, expected):
    """Drive every generated branch with every compatible initial state."""
    def visit(node, belief):
        if type(node) == int:
            check([k for k,_ in belief] == [node], "wrong reported initial state")
            return 0
        reset, action, kids = node
        check(type(reset) is bool and type(action) is int and action in menu, "bad trial")
        next_ = {}
        for a,b in belief:
            dest = moves[a if reset else b][action]
            next_.setdefault(labels[dest], []).append((a,dest))
        check(len(kids) == len(next_) and {tuple(x) for x,_ in kids} == set(next_), "branch set")
        return 1+max(visit(child, next_[tuple(x)]) for x,child in kids)

    for (label, node), group, price in zip(policy,groups,expected,strict=True):
        check(tuple(label) == labels[group[0]], "unexpected initial read")
        check(visit(node,[(i,i) for i in group]) == price, "tree price")


def open_loop(group, menu, limit, labels, moves):
    """BFS over reset schedules fixed after seeing only the initial weights."""
    pairs = list(combinations(range(len(group)),2))
    if not pairs:
        return ()
    queue = [(group, tuple(pairs), ())]
    visited = {(group, tuple(pairs))}
    for states, tied, word in queue:
        if len(word) == limit:
            continue
        for restart in (False,True):
            source = group if restart else states
            if restart and states == group:
                continue
            for action in menu:
                future = tuple(moves[s][action] for s in source)
                if future == source:
                    continue
                same = tuple((a,b) for a,b in tied if labels[future[a]] == labels[future[b]])
                history = (*word,(restart,action))
                if not same:
                    return history
                if (future,same) not in visited:
                    visited.add((future,same))
                    queue.append((future,same,history))
    return None


def verify():
    model, log = load_bytes()
    _,_,examples = alphabet(model,log)
    mode = model["machines"]["weights"]
    labels = list(map(tuple,mode["outputs"]))
    moves = mode["transitions"]
    every = tuple(range(25))
    groups = [tuple(i for i,r in enumerate(labels) if r == y) for y in dict.fromkeys(labels)]
    program = json.loads(Path("model/replay-probes.json").read_bytes())
    summary = json.loads((ROOT/"probes.json").read_bytes())
    needs, minimal, witnesses = family(labels,moves,summary)

    # The lesson set from the signed-decoder theorem is a fixed comparison.
    core = tuple(examples.index(v) for v in ((3,1,1), (2,1,4), (2,4,1)))
    depths, parts = partitions(labels,moves,core)
    check(depths == [49,101,112], "teaching comparison")
    unresolved = [(i,j) for i,j in combinations(range(len(labels)),2) if parts[i] == parts[j]]
    additions = [j for j in every if partitions(labels,moves,(*core,j))[0][-1] == len(labels)]
    check([examples[j] for j in additions] == [(2,3,4),(5,2,1)], "supplement tasks")
    check(all(2 in subset for subset in minimal), "missing decisive task")
    best = prices(labels,moves,groups,every,4)
    check(best == summary["unrestricted"] and max(best) == 4, "unrestricted minimax price")
    small = []
    winners = []
    sizes = []
    for k in (4,5):
        count = 0
        top = []
        for menu in combinations(every,k):
            if any(not set(menu).intersection(choice) for choice in needs):
                continue
            count += 1
            cost = prices(labels,moves,groups,menu,5 if k == 4 else 4)
            if k == 4:
                check(max(cost) == 5, "a smaller menu attains the global cost")
                small.append((menu,cost))
            if max(cost) == 4:
                top.append(menu)
                winners.append((sum(cost),menu,cost))
        sizes.append((k,count,top))
    check(pack(summary["options"]) == pack(sizes) and pack(summary["smallest"]) == pack(small),
          "incomplete search")
    check([(k,n,len(top)) for k,n,top in sizes] == [(4,6,0),(5,144,18)], "menu width")
    _, selected, caps = min(winners)
    check(list(selected) == program["menu"] == [2,5,6,7,11], "wrong menu")
    check(caps == summary["price"] == best, "group cost mismatch")
    verify_tree(program["policy"], labels, moves, selected, groups, caps)

    # First-step impossibility, even with access to every task type.
    ten = max(groups, key=len)
    check(len(ten) == 10, "no ten-state collision")
    unchanged = []
    for j in every:
        after = tuple(moves[i][j] for i in ten)
        if len(set(after)) == len(ten):
            check(after == ten, "informative no-reset trial")
            unchanged.append(j)
    check(unchanged == [0,1,21], "no-reset witness")

    # Strong control. A fixed schedule for each initial weight already matches
    # the global worst-case cost. Check if any individual group gains from feedback.
    schedules = [open_loop(g,selected,4,labels,moves) for g in groups]
    check(all(s is not None for s in schedules), "missing nonadaptive control")
    gain = [i for i,(s,cost) in enumerate(zip(schedules,caps,strict=True)) if len(s)>cost]
    check(len(gain) == 1 and caps[gain[0]] == 3, "local adaptation result")
    check(open_loop(groups[gain[0]],every,3,labels,moves) is None, "better nonadaptive probe")

    print("Four task types are necessary and sufficient. Six minimum menus, each costs five.")
    print("18 five-task menus attain four. Selected", [examples[j] for j in selected])
    print("Worst adaptive group costs", dict(Counter(caps)))
    print("Fixed schedules",dict(Counter(map(len,schedules))),"sole improvement at",labels[groups[gain[0]][0]])
    print("Without reset only", unchanged, "preserve all ten candidates and each fixes them all")
    return dict(obligations=witnesses, unresolved=unresolved, repairs=additions,
                groups=groups, open_loop=schedules, improved=groups[gain[0]], unchanged=unchanged)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    result = pack(verify())
    if args.record:
        with EXTRA.open("xb") as dest:
            dest.write(result)
    check(EXTRA.read_bytes() == result, "changed diagnostic proof")
