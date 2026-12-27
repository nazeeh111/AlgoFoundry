"""Independent audit of the minimum augmentation from stored measurements.

No learner imports. Build the proof catalogue afresh from oriented
hinges. Simulate caps by declaring examples solved on whole levels
of the subset lattice. Optimize costs with the older bit-set solver
and a separate forward shortest-path recurrence for the tie bound.
"""
from argparse import ArgumentParser
from math import comb
from pathlib import Path
import runpy

game = runpy.run_path(str(Path(__file__).with_name("proof_game.py")))
v = game["v"]
read, raw, check, Library, D = (v[k] for k in ("read","raw","check","Library","D"))
stage, branch, bill, cost = (v[k] for k in ("stage","branch","bill","cost"))


def cap_certificate(src, extra, rival, target, record):
    rows = src+extra
    prices = [bill(rival,x,h) for x,h in extra]
    caps = [max(p-1,1) for p in prices]
    ending = [0]*(D+1)
    for j,depth in enumerate(caps,len(src)):
        ending[depth] |= 1 << j
    for i in range(D):
        ending[i+1] |= ending[i]
    covered = [bits | ending[m.bit_count()] for m,bits in enumerate(stage(rows))]
    optimum = branch(rows,covered,target,0)
    plan = record["plan"]
    check(plan["prefix"] == [target] and plan["test"] == target and
          type(plan["cut"]) is int, "incorrect cap witness")
    candidate = cost(plan,src)
    reductions = [[i,p-1-c] for i,(p,(x,h)) in enumerate(zip(prices,extra,strict=True))
                  for c in [bill(plan,x,h)] if p-1 > c]
    incumbent = cost(rival,src)
    margin = optimum["value"] - sum(caps) - incumbent
    check(margin == candidate - incumbent - sum(x[1] for x in reductions), "wrong capped optimum")
    check(record == dict(gap=margin,price=1,bonus=reductions,anchor=incumbent,
                         competitor=candidate,cap_sum=sum(caps),value=optimum["value"],
                         plan=plan), "cap certificate mismatch")
    return margin


def first_cost(root, item):
    # Inspect the first depth at which some support has been met.
    for k in range(1,D):
        if any((s | (1 << root)).bit_count() <= k for s in item[1]):
            return k
    return D


def cover(intervals, optional):
    size = 0
    checked = []
    for record in intervals:
        yes, no = map(frozenset,(record["required"],record["absent"]))
        check(not (yes & no) and yes|no <= optional, "invalid interval")
        check(all(u & no or w & yes for u,w in checked), "overlapping intervals")
        size += 1 << len(optional-yes-no)
        checked.append((yes,no))
    check(size == 1 << len(optional), "missing proof libraries")
    return size


def replay(table, lib, rows):
    """Every upper solve and lower charge of the newly trained map."""
    check(table["rules"] == len(lib.full) and table["base"] == sorted(lib.fixed),
          "changed retraining library")
    entries = table["solves"]
    certificates = []
    for item in entries:
        upper = lib.full-set(item["disabled"])
        result = v["minimum"](lib.subset(rows,upper),item["fit"])
        certificates.append(dict(loss=result["loss"],roots=result["roots"],
                                 gaps=result["optimal_gaps"],fixed=result["fixed"]))
    seen = []
    def walk(node,low,high):
        j = node["fit"]
        item = entries[j]
        check(high == lib.full-set(item["disabled"]), "wrong upper library")
        current = cost(item["fit"]["adaptive"],lib.subset(rows,low))
        expected = certificates[j]["loss"]
        if "test" not in node:
            check(expected == current == node["loss"], "incomplete transfer")
            check(node["coverage"] == 1 << len(high-low), "wrong size")
            seen.append(j)
            return
        i = node["test"]
        check(i in high-low and current-expected == node["gap"] > 0, "invalid split")
        walk(node["present"],low|{i},high)
        walk(node["absent"],low,high-{i})
    walk(table["root"],lib.fixed,lib.full)
    check(sorted(seen) == list(range(len(entries))), "unused or missing solve")
    return certificates


def audit(data):
    ref = read(Path("results/program-map.json"))
    lib = Library(ref["rules"])
    logs = lib.samples()
    rows = logs["history"]
    history = [tuple(k) for batch in read(Path("results/unpriced-sequence.json")) for k in batch]
    keys = list(map(tuple,read(Path("results/unpriced/balanced.json"))["inputs"]))
    balanced = dict(zip(keys,logs["balanced"],strict=True))
    pool = sorted(set(balanced)-set(history))
    check(len(history)==len(set(history))==data["history"]==2160 and
          len(keys)==len(balanced)==2160 and len(pool)==data["pool"]==1815, "sample identities")
    extra = [balanced[k] for k in pool]
    source = lib.subset(rows,lib.full)
    orig = lib.subset(rows,lib.fixed)
    new = lib.subset(extra,lib.full)
    base = lib.subset(extra,lib.fixed)
    cert = data["certificate"]
    a,b = cert["original"], cert["switched"]
    root,rival = cert["root"],cert["rival"]
    check(a["prefix"] == [root] and b["prefix"] == [rival] and root != rival
          and a["test"] == root and b["test"] == rival, "wrong initial actions")
    # Recover the selected orders using the audited response tree.
    history_map = ref["samples"]["history"]
    for name,w in (("absent",a),("present",b)):
        node = history_map["root"]
        while "test" in node:
            node = node[name]
        check(history_map["solves"][node["fit"]]["fit"]["adaptive"] == w, "wrong anchor")

    g = cap_certificate(source,new,b,root,cert["lower"])
    check(len(cert["lower"]["bonus"]) == 1, "missing exceptional example")
    j = cert["lower"]["bonus"][0][0]
    e = pool[j]
    check(cert["special"] == [list(e)], "different teaching example")
    h = cap_certificate(source,new[:j]+new[j+1:],b,root,cert["excluded"])
    size = g+1
    take = g
    check(size == cert["size"] and cert["necessary"] and h >= size, "sharpness")
    maximum = cost(b,source)+sum(sorted((bill(b,*r) for r in new),reverse=True)[:size])
    first,delayed = v["first_bounds"](stage(source),len(source))
    check(first == cert["first"] and delayed == cert["delayed"] and
          maximum == cert["rival_cap"] < delayed, "possible delayed test")

    eligible = []
    charges = []
    for i,(u,o) in enumerate(zip(new,base,strict=True)):
        if i == j:
            continue
        lo,hi = first_cost(root,u),first_cost(rival,u)
        if lo == bill(a,*o) and lo+1 == hi == bill(b,*u):
            eligible.append(pool[i])
            charges.append(lo)
    check(list(map(list,eligible)) == cert["screened"] and
          cert["certified_sets"] == comb(len(eligible),take), "screening")
    selected = [e,*eligible[:take]]
    check(len(set(selected)) == size and cert["selected"] == list(map(list,selected)), "example set")
    head = first_cost(root,new[j])
    check(head == bill(a,*base[j]) == cert["witness_cost"], "exceptional cost")
    ceiling = cost(a,orig)+head+sum(sorted(charges,reverse=True)[:take])
    check(ceiling == cert["old_cap"] < delayed, "excess cost")
    other = {}
    for i,c in enumerate(first):
        if i not in {root,rival} and c <= ceiling:
            other[str(i)] = branch(source,stage(source),i,0)["value"]
            check(other[str(i)] > ceiling, "unexcluded root")
    check(other == cert["other"], "missing competitor check")
    print("sharp budget",size,"unique necessary row",e,"screen",len(eligible),flush=True)

    count = cover(cert["corners"],lib.extra)
    gaps = []
    scale = len(rows)*D+1
    for item in cert["corners"]:
        lo = lib.fixed|set(item["required"])
        hi = lib.full-set(item["absent"])
        upper = lib.subset(rows,hi)
        best = branch(upper,stage(upper),root,0)["value"]
        # Lexicographic optimization by a forward recurrence, with signed
        # level weights. Verify the claimed worst old cost independently.
        joined = game["weighted"](root,upper,[stage(upper),stage(orig)],[scale,-1])
        worst = best*scale-joined
        check(best == item["best"] == cost(a,lib.subset(rows,lo)) and
              worst == item["original_max"] == cost(a,orig), "old tie escaped")
        changed = lib.subset(rows+[extra[j]],hi)
        rhs = branch(changed,stage(changed),rival,0)["value"]
        gap = rhs+take-(best+head)
        check(rhs == item["rival_with_special"] and gap == item["margin"] > 0,
              "rival could survive")
        gaps.append(gap)
    result = replay(data["retrained"], lib, rows+[balanced[k] for k in selected])
    return dict(libraries=count, minimum=size, mandatory=e, eligible=len(eligible),
                sets=comb(len(eligible),take), unit_gaps=[g,h],
                margins=gaps, replay=result)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("results/teaching-order.json"))
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    report = audit(read(args.source))
    with args.out.open("xb") as f:
        f.write(raw(report))
    print("verified",report["minimum"],report["libraries"],flush=True)
