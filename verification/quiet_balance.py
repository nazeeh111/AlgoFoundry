"""Independent finite proof of the mass threshold and the two-block effect.

All identifiers come from the public comparison grammar. This verifier has
no imports from the fitter, the deployed algorithm or the witness search.
Integers represent unnormalized weights. Proofs use every possible failed
inequality, including the ones a typical verifier never chooses.
"""
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.quiet_game import (
    PRIVATE, UNIVERSE, DELTA, accepts, check, concrete, load, potential, solutions,
)
from verification.quiet_prior import ACTIONS, lessons, positive, unpack
from verification.routed_quiet import read as course

PROOF = Path("results/routed/balance-proof.zlib")
DIGEST = "f0e37014cd7ad2e35735ae870734bcc21980a314681190185999919e339b017f"
MODEL = Path("model/quiet-balance.json")
EXPECTED = "4664f843cbda686c23fd2c19d7cd57409f0790bed2ace410c3ca5f25ce845bbc"
REPORT = Path("results/routed/balance.json")
ORDER = {w: j for j, w in enumerate(ACTIONS)}
NAMES = tuple(ORDER[w] for w in PRIVATE)
IDX = {v: i for i, v in enumerate(NAMES)}


def members(m):
    while m:
        i = m.bit_length()-1
        yield i
        m ^= 1 << i


@lru_cache(None)
def universe():
    profiles = {w: potential(w) for w in PRIVATE}
    family = set(profiles.values())
    maximal = {d for d in family if not any(d < e for e in family)}
    menu = tuple(sorted(min(ORDER[w] for w in PRIVATE if profiles[w] == d) for d in maximal))
    support = {d: sum(1 << j for j, w in enumerate(menu) if d in profiles[ACTIONS[w]])
               for d in sorted(set().union(*maximal))}
    check(len(menu) == 75 and len(support) == 197, "envelope counts")
    return menu, (1 << len(menu))-1, support


def audit_proof(artifact):
    """Each edge must be true in all reachable leaves, even in shared subtrees."""
    check(artifact["prefix"] == [280, 579], "forced prefix")
    books = list(map(concrete, artifact["books"]))
    check(all(solutions(ds) for ds in books), "infeasible lower witness")
    visited = set()
    paths = []

    def walk(node, prefix):
        check(type(node) is int and -len(books) <= node < len(artifact["nodes"]), "bad index")
        visited.add(node)
        if node < 0:
            check(len(prefix) == 7 and set(prefix) <= books[-1-node], "false leaf")
            paths.append((prefix, -1-node))
            return
        branches = artifact["nodes"][node]
        replies = [d for d, child in branches]
        check(replies and len(prefix) < 7 and not solutions(prefix + tuple(replies)),
              "an action avoids every rejection")
        for d, child in branches:
            check(type(d) is int and 0 <= d < 729 and d not in prefix and child < node,
                  "cycle or impossible step")
            walk(child, prefix + (d,))

    walk(artifact["root"], (280, 579))
    check(visited == set(range(-len(books), len(artifact["nodes"]))), "unused proof component")
    return paths


@lru_cache(maxsize=8192)
def children(state):
    grouped = {}
    for d, family in universe()[2].items():
        child = state & family
        if child and accepts(d) != UNIVERSE:
            grouped[child] = grouped.get(child, UNIVERSE) & accepts(d)
    return tuple((child, child.bit_count(), passed) for child, passed in grouped.items())


def best(state, base, delta):
    """Binary search on the mass cap, with an independent candidate ordering."""
    rows = [(size*base + sum(v for bit, v in delta if bit & child), passed)
            for child, size, passed in children(state)]

    def under(limit):
        active = UNIVERSE
        for value, passed in rows:
            if value > limit:
                active &= passed
                if not active:
                    break
        return active

    low, high = -1, max((v for v, _ in rows), default=0)
    while high-low > 1:
        middle = (low+high)//2
        if under(middle):
            high = middle
        else:
            low = middle
    return high, under(high)


@lru_cache(maxsize=8192)
def earliest(candidates):
    return min(NAMES[i] for i in members(candidates))


def certify(gain=None, loss=None, other=None, step=0, all_ties=False):
    """Compute the maximum depth over every rejection with nonempty support.

    A rejection outside support already resolves infeasibility. Count one
    for the final paid acceptance or the last refuting rejection.
    """
    _, root, _ = universe()
    if gain is None:
        base, delta = 1, ()
    elif other is None:
        base, delta = 2, ((1 << gain, 1), (1 << loss, -1))
    else:
        base = 8
        delta = ((1 << gain, 4), (1 << loss, step-4), (1 << other, -step))

    @lru_cache(None)
    def depth(s):
        cap, choices = best(s, base, delta)
        if not all_ties:
            choices = 1 << IDX[earliest(choices)]
        value = 1
        for child, n, yes in children(s):
            if choices & ~yes:
                check(child < s and 0 < n*base+sum(x for b, x in delta if b & child) <= cap,
                      "invalid successor")
                value = max(value, 1+depth(child))
        return value

    result = [depth(root), depth.cache_info().currsize]
    depth.cache_clear()
    return result


def risk_table(state):
    rows = {}
    for i in range(len(PRIVATE)):
        failed = [(size, child) for child, size, yes in children(state) if not (yes >> i) & 1]
        worst = max(size for size, _ in failed)
        rows[NAMES[i]] = worst, [c for k, c in failed if k == worst]
    return rows


def boundary():
    """Identify all choices that can matter within 1/150 of uniform."""
    menu, root, masks = universe()
    opening = risk_table(root)
    check([w for w, (r, _) in opening.items() if r <= 31] == [14512]
          and opening[14512][0] == 30, "opening gap")
    check(not positive(ACTIONS[14512], DELTA[280]), "first reply")
    state = masks[280]
    check(state.bit_count() == 20, "first child")
    second = risk_table(state)
    near = {w: r for w, (r, _) in second.items() if r <= 13}
    check(near == {11312: 12, 8444: 13, 11317: 13, 11953: 13, 13552: 13},
          "second gap")
    # Among the four alternatives, only 8444 precedes 11312.
    small, large = state & masks[579], state & masks[316]
    for w, size, child, d in ((11312, 12, small, 579), (8444, 13, large, 316)):
        check(second[w] == (size, [child]) and not positive(ACTIONS[w], DELTA[d]),
              "largest reply")
        runner_up = max(n for c, n, yes in children(state)
                        if c != child and not (yes >> IDX[w]) & 1)
        check(runner_up == 10, "runner-up child size")
    plus = sorted(members(small & ~large))
    minus = sorted(members(large & ~small))
    check(len(plus) == 6 and len(minus) == 7, "transfer sets")
    return plus, minus


def replay(book, gain, loss, step=None):
    """Check one genuine fixed book, recomputing every proposal by direct scores."""
    target = concrete(book["groups"])
    lead = book["leading"]
    check(len(set(lead)) == len(lead) == 7 and set(lead) <= target and solutions(target),
          "invalid order witness")
    _, state, masks = universe()
    weights = [2]*75 if step is None else [8]*75
    if step is None:
        weights[gain] += 1
        weights[loss] -= 1
    else:
        weights[16] += 4
        weights[10] -= 4-step
        weights[28] -= step
    programs = []
    for expected in [*lead, None]:
        risk = {d: sum(weights[j] for j in members(state & mask)) for d, mask in masks.items()}
        ordered = sorted(risk, key=risk.get, reverse=True)
        def key(w):
            return next((risk[d] for d in ordered if not positive(w, DELTA[d])), 0), ORDER[w]
        w = min(PRIVATE, key=key)
        bad = next((z for z in lead + sorted(target-set(lead)) if not positive(w, DELTA[z])), None)
        check(bad == expected, "wrong fixed-order transcript")
        programs.append(ORDER[w])
        if bad is not None:
            state &= masks[bad]
    return programs


def training():
    """Recover the deployed weights using independent source labels and updates."""
    menu = universe()[0]
    data = list(lessons(course()[1]))
    fit = unpack("results/routed/balance-fit.zlib")
    check(fit["menu"] == list(menu), "source program indices")
    blocks, examples = [], []
    for n, (tasks, stage) in enumerate(zip(data, fit["stages"], strict=True), 2):
        counts = [0]*75
        rows = []
        for address, ds in tasks:
            hit = [i for i, j in enumerate(menu) if all(positive(ACTIONS[j], d) for d in ds)]
            rows.append([address, format(sum(1 << i for i in hit), "x")])
            for i in hit:
                counts[i] += 1
            if n <= 3:
                values = list(product(range(1, n+2), repeat=n))[address]
                examples.append((values, set(hit)))
        check(stage == dict(n=n, updates=rows, counts=counts), "changed vote history")
        blocks.append(counts)
    old = [a+b for a, b in zip(*blocks[:2], strict=True)]
    new = blocks[2]
    ordered = sorted(range(75), key=lambda i: (-new[i], i))
    first = ordered[0]
    rivals = ordered[1:]
    champions = [i for i in rivals if old[i] == max(old[j] for j in rivals)]
    donor = champions[0]
    pooled = sorted(range(75), key=lambda i: -(old[i]+new[i]))
    check((first, donor, rivals[0], pooled[:2]) == (16, 26, 39, [16, 39]), "training choice")
    check((new[first], new[donor], new[rivals[0]]) == (214, 202, 208), "hit counts")
    raw = MODEL.read_bytes()
    expected = [2+int(i == first)-int(i == donor) for i in range(75)]
    check(sha256(raw).hexdigest() == EXPECTED and json.loads(raw) == expected, "fitted masses")

    # An old champion survives every subset. Therefore the strongest
    # challenger is the earliest new-ranked remaining intersection member.
    check(old[donor] == len(examples) == 28, "incomplete champion")
    decisive = [list(x) for x, hit in examples if rivals[0] not in hit]
    for x, hit in examples:
        check(donor in hit, "champion missing")
        if list(x) in decisive:
            check(not hit.intersection(rivals[:rivals.index(donor)]), "other donor survives")
    check(len(decisive) == 5, "decisive lessons")
    check(16 not in dict(examples)[(3, 1, 1)], "expected the new winner to fail")
    return dict(decisive=decisive, older=sorted(champions),
                leading=[[i, old[i], new[i]] for i in ordered[:5]],
                subsets=(1 << len(examples)) - (1 << (len(examples)-len(decisive))))


def paired_bound():
    """Feasible tasks, shared fixed order. Prove that neither cost gap can exceed four.

    Both first proposals coincide. When one policy succeeds in two calls,
    all rejections of the other must pass the successful program. A
    remaining gap of five requires late=8 and learned=3. Exclude this
    by checking the entire set of seven-rejection late transcripts.
    """
    _, root, masks = universe()

    @lru_cache(None)
    def move(state, loss):
        _, mask = best(state, 2, ((1 << 16, 1), (1 << loss, -1)))
        return IDX[earliest(mask)]

    @lru_cache(None)
    def height(state, loss, solved):
        j = move(state, loss)
        # Keep individual replies separate here. Two with the same child
        # can differ in whether they pass the other policy's final program.
        return 1 + max((height(state & family, loss, solved)
                        for d, family in masks.items() if state & family
                        and not (accepts(d) >> j) & 1 and not solved & ~accepts(d)), default=0)

    fast_bounds = []
    for short, long in ((26, 39), (39, 26)):
        check(move(root, short) == move(root, long) == IDX[14512], "first proposal")
        total = max(1 + height(state, long, 1 << move(state, short))
                    for d, state in masks.items() if not (accepts(d) >> IDX[14512]) & 1)
        check(total <= 6, "more than six against a two-call solution")
        fast_bounds.append(total)

    def longest(state, prefix):
        if len(prefix) == 7:
            yield prefix, state
            return
        j = move(state, 39)
        for d, family in masks.items():
            child = state & family
            if child and not (accepts(d) >> j) & 1 and height(child, 39, 0) == 7-len(prefix):
                yield from longest(child, prefix + (d,))

    count = 0
    for path, final in longest(root, ()):
        count += 1
        state = masks[path[0]]
        target = solutions(path)
        check(not (target >> move(state, 26)) & 1, "two-call conflict")
        for d, family in masks.items():
            if not final & family or (accepts(d) >> move(state, 26)) & 1:
                continue
            # A possible second reply on this same book must be in at least
            # one common envelope and pass the eighth (successful) proposal.
            if (accepts(d) >> move(final, 39)) & 1:
                check(not (target >> move(state & family, 26)) & 1,
                      "possible three-call solution against eight")
    check(count == 142, "longest-path inventory")
    height.cache_clear()
    move.cache_clear()
    return dict(at_two=fast_bounds, long_paths=count)


def calculate():
    artifact = load(PROOF, DIGEST)
    paths = audit_proof(artifact)
    plus, minus = boundary()
    examples = artifact["examples"]
    uniform = certify()
    arbitrary = certify(all_ties=True)
    check(uniform[0] == arbitrary[0] == 8, "greedy bound")
    winners, exclusions = [], []
    for i, j in product(plus, minus):
        depth, states = certify(i, j)
        if j == 53:
            check(depth == 8, "expected exceptional donor")
            exclusions.append(replay(examples["excluded"], i, j))
        else:
            check(depth == 7, "threshold policy")
            winners.append([i, j, states])
    check(len(winners) == 36 and len({tuple(row) for row in exclusions}) == 1,
          "unexpected classification")
    line = []
    for step in (1, 2, 3):
        depth, states = certify(16, 10, 28, step)
        example = examples["left" if step == 1 else "right"]
        check(depth == 8, "interior cost")
        line.append([step, states, replay(example, 16, 10, step)])
    warm, cold = certify(16, 26), certify(16, 39)
    check(warm[0] == 7 and cold[0] == 8, "matched controls")
    return dict(books=len(artifact["books"]), nodes=len(artifact["nodes"]), paths=len(paths),
                paired=paired_bound(),
                uniform=uniform, any_ties=arbitrary, learned=warm, late=cold, training=training(),
                gain=plus, loss=minus, optimal=winners, exception=exclusions[0], segment=line)


if __name__ == "__main__":
    result = calculate()
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    else:
        check(sys.argv[1:] == [], "unexpected option")
        check(result == json.loads(REPORT.read_bytes()), "analysis differs")
        print("Uniform, any ties, learned, last only (depth and states)",
              *(result[key] for key in ("uniform", "any_ties", "learned", "late")))
        print("Real obstruction", result["books"], "books,", result["paths"], "paths")
        print("Threshold transfers", len(result["optimal"]), "out of", 75*74)
        print("Sufficient early examples", result["training"]["decisive"])
