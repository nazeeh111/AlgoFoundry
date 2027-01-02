"""Reconstruct the nine printed tables from the game, trial and training records."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.acquire import lower
from verification.balance_sources import constraints
from verification.quiet_balance import IDX, universe
from verification.quiet_game import DELTA, PRIVATE, accepts, check, potential, solutions
from verification.quiet_guard import move
from verification.quiet_prior import ACTIONS

BASE = Path("paper/vote")
if not (BASE/"vote.tex").is_file() and Path.cwd().name == "anc":
    BASE = Path("..")


def report(name):
    return json.loads(Path("results", name+".json").read_bytes())


def read_tables(text):
    out = {}
    for match in re.finditer(r"\\tab\{([a-z]+)\}", text):
        block = text[match.end():].split(r"\end{tabular}", 1)[0]
        check(r"\toprule" in block and r"\bottomrule" in block, "missing table delimiters")
        raw = block.split(r"\midrule", 1)[1].split(r"\bottomrule", 1)[0]
        raw = re.sub(r"\\midrule|\[4pt\]", "", raw)
        lines = [x for x in raw.split(r"\\") if x.strip()]
        check(match[1] not in out, "duplicate table")
        out[match[1]] = [[" ".join(y.replace("$", "").split()) for y in x.split("&")]
                         for x in lines]
    return out


def join(group, sep=", "):
    return sep.join(map(str, group))


def signed_boundary():
    """Negative control. A signed sum need not offer private readings."""
    from algofoundry.quiet_acquire import load
    d = (1, -1, -1, 0, 0, 0)
    check(constraints((2, 1)) == {d} and DELTA[499] == d, "signed pair")
    w = (1, -1, 0, -1, 0, 0)
    check(w in PRIVATE and 499 not in potential(w), "missing private-symbol obstruction")

    def margin(u):
        return sum(a*b for a, b in zip(u, d, strict=True))

    target = {u for u in PRIVATE if margin(u) > 0}
    check(w in target and margin(w) == 2 and len(target) == 491, "signed success set")
    labels = load().recover(lambda u: d if margin(u) <= 0 else None)
    observed = {ACTIONS[j] for j in labels.identifiers()}
    check(observed < target and w not in observed and len(observed) == 109,
          "out-of-domain example changed")


def arithmetic():
    labels = {}
    for signs in product((-1, 0, 1), repeat=4):
        val = sum(a*b for a, b in zip((5, 3, 3, 4), signs, strict=True))
        if val > 0:
            labels.setdefault(val, set()).add("".join(k for k, v in zip("ABCD", signs) if v))

    def word(n):
        return [int(any(len(s) == m and ("A" in s) == yes for s in labels[n]))
                for m in (1, 2, 3) for yes in (True, False)]

    rows = []
    for a, s, b, t in ((1, "ABC", 4, "D"), (8, "AB", 1, "CD"),
                        (4, "ABD", 3, "C"), (5, "A", 2, "BCD")):
        check(s in labels[a] and t in labels[b] and not set(s) & set(t), "invalid source")
        d = tuple(i-j for i, j in zip(word(a), word(b), strict=True))
        terms = list(zip(d, "abcdef"))
        expr = "+".join(c for x, c in terms if x == 1)+"".join("-"+c for x, c in terms if x == -1)
        rows.append([DELTA.index(d), f"{a} from {s}", f"{b} from {t}", expr])
    check(solutions(r[0] for r in rows) == 1 << IDX[8444], "missing unique solution")
    v = DELTA[316]
    check(v in constraints((3, 1, 1)) and
          [sum(x*y for x, y in zip(ACTIONS[k], v)) for k in (8444, 11344, 11312)] == [0, -1, 1],
          "first lesson margins")
    return rows


def synthesis():
    menu, _, supports = universe()
    t = supports[280]
    risk = {}
    for j in sorted(IDX):
        cost = max(((v & t).bit_count() for d, v in supports.items()
                    if not accepts(d) >> IDX[j] & 1), default=0)
        if cost <= 13:
            risk[j] = cost
    cap = [[j, "("+join(ACTIONS[j], ",")+")" if j <= 11312 else "Later", c]
           for j, c in risk.items()]
    roles = {16: "Recipient", 39: "Donor without early evidence", 26: "Donor with both blocks"}
    learn = [[i, menu[i], past, recent, roles.get(i, "")]
             for i, past, recent in report("routed/balance")["training"]["leading"]]
    repair = []
    model = json.loads(Path("model/quiet-guard.json").read_bytes())
    for ids, j in model["repairs"]:
        s = sum(1 << i for i in ids)
        check(move(s, 0) == move(s, 39), "different references")
        repair.append([r"\{"+join(ids, ",")+r"\}", move(s, 0), j])
    return dict(cap=cap, learn=learn, four=arithmetic(), repair=repair)


def experiment():
    study = report("field/totals")
    check(not study["passed"] and study["sizes"]["primary"] == 177 and
          study["sizes"]["new_solutions"] == 105, "wrong study")
    generator = [
        ["Pulse", "Time 0--5, signed size 1--3",
         "Convolve with (1,2,3,2,1) and read times 4 and 5.", "3, 3"],
        ["Ring", "Node 0--6, mass 1--4",
         "Twice replace each mass by twice itself plus both neighbors. Read nodes 0 and 2.", "4, 4"],
        ["Packet", "Size 1--12, copies 1--3", "Total repeated size and number of packets.", "5, 2"],
        ["Tree", "Leaf 0--7, load 1--9",
         "Total load and largest total at any sibling pair.", "4, 3"],
    ]
    names = ["No learning", "Signed counts", "Add Drop and Exchange", "Balanced, all families",
             "Bucket alone", "Remove signed counts", "Pool symbolic counts alone",
             "Cyclic shift of weights", "Omit the planner", "Trained opening alone",
             "Archive with planner", "Earlier value with planner", "Uniform greedy",
             "Late greedy", "One-vote greedy"]
    ids = ("plain signed pair field latest symbolic clean_pool permuted unplanned fixed_open "
           "archive depth_trained uniform late learned").split()
    scores = [[label, *[result[k][j][0] for k in ("primary", "new_solutions")
                       for result in study["results"]]] for label, j in zip(names, ids, strict=True)]
    paired = []
    exact = report("routed/priority")["primary"]["differences"]
    for tag, label in (("pooled", "Pool with signed tie break"), ("latest", "Bucket only"),
                       ("field", "Balanced model"), ("fixed_open", "Trained opening alone"),
                       ("archive", "Archive with planner"), ("signed", "Signed model"),
                       ("plain", "Untrained planner")):
        lo, hi, mean = exact["clean_pool/"+tag][:3]
        v = Fraction(mean)
        decimal = Decimal(v.numerator)/v.denominator
        shown = str(decimal.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)) if v else "0"
        paired.append([label, lo, hi, shown])
    return dict(generators=generator, scores=scores, paired=paired)


def acquisition():
    proof = lower()
    star = []
    for mode, source, target in [("Delete", "base", "failed"), ("Add", "add", "changed")]:
        star += [[mode, join(a), join(b)] for a, b in zip(proof[source], proof[target], strict=True)]
    costs = report("routed/acquire-cost")
    fit = []
    for label, j in (("Complete sweep", "sweep"), ("Use rejections only", "eliminate"),
                     ("First unresolved", "simple"), ("Smallest original envelope", "smallest"),
                     ("Direct greedy", "greedy"), ("Sixteen-call policy", "certified")):
        fit.append([label, *[f"{costs[k]['costs'][j][0]:,}" for k in ("fit", "panel", "reverse")]])
    return dict(star=star, fit=fit)


def verify():
    text = (BASE/"vote.tex").read_text()
    signed_boundary()
    actual = read_tables(text)
    expected = {**synthesis(), **experiment(), **acquisition()}
    check(actual.keys() == expected.keys(), "missing table")
    for key, rows in expected.items():
        want = [list(map(str, r)) for r in rows]
        check(actual[key] == want, ("printed data changed", key, actual[key], want))
    figs = re.findall(r"\\fig\{([a-z]+)\}", text)
    check(len(set(figs)) == len(figs) == 7 and all((BASE/(x+".pdf")).read_bytes().startswith(b"%PDF")
                                                  for x in figs), "figures")
    refs = re.findall(r"\\bibitem\{([a-z]+)\}", text)
    links = {k for t in re.findall(r"\\cite\{([^}]+)\}", text) for k in t.split(",")}
    check(set(refs) == links and len(refs) == len(links) == 27, "unresolved citation or duplicate")
    header = report("field/registration")
    check(header["plan"] in text and header["seed"] == header["plan"], "seed mismatch")
    for path, digest in header["inputs"].items():
        check(sha256(Path(path).read_bytes()).hexdigest() == digest, "source changed")
    print("Checked", len(actual), "tables with", sum(map(len, actual.values())), "rows,",
          len(figs), "figure bindings and", len(refs), "citation keys and signed counterexample")


if __name__ == "__main__":
    verify()
