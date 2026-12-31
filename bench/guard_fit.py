"""Synthesize a small correction with absolute and relative deadlines.

Use the learned move at a critical first rejection. Try cached replay
at each second rejection. Synthesize the unresolved branch by tracking
short reference transcripts compatible with observations so far.
This is an offline planning procedure separate from the weight fit.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algofoundry.quiet_balance import FULL, IDS, Prior, bits, load, problem
from algofoundry.quiet_guard import CODES, MODEL
from algofoundry.routed import require
from bench.balance_fit import fit, transfer
from bench.routed_train import pack

BIT = {w: 1 << i for i, w in enumerate(IDS)}
REPORT = Path("results/routed/guard-fit.json")
LIMIT = 7


class Planner:
    def __init__(self, reference, learned):
        self.reference = reference
        self.learned = learned
        self.masks = {CODES.index(d): mask for mask, _, d in problem().replies}
        self.ok = {CODES.index(d): ok for _, ok, d in problem().replies}
        self.root = problem().initial
        self.moves = {}
        self.heights = {}

    def ref(self, s):
        if s not in self.moves:
            self.moves[s] = self.reference.choose(s)[0]
        return self.moves[s]

    def failures(self, s, candidates):
        for d, m in self.masks.items():
            if s & m and candidates & ~self.ok[d]:
                yield d, s & m

    def depth(self, s):
        if s not in self.heights:
            self.heights[s] = 1 + max((self.depth(t) for _, t in self.failures(s, BIT[self.ref(s)])),
                                      default=0)
        return self.heights[s]

    def compile(self):
        require(self.depth(self.root) == LIMIT+1, "unexpected reference height")
        hot = [(d, t) for d, t in self.failures(self.root, BIT[self.ref(self.root)])
               if self.depth(t) >= LIMIT]
        require(len(hot) == 1, "need exactly one overloaded branch")
        (d, s), = hot
        insert = self.learned.choose(s)[0]
        require(insert != self.ref(s), "no alternative predicted")
        # Only the paid probes change 'paid'. The shadow can reuse a failure
        # returned by the inserted move. Six failures must leave a singleton.
        frontier = Counter()

        def replay(known, shadow, paid, reply):
            if paid == LIMIT-1:
                frontier[reply, known.bit_count()] += 1
                return
            w = self.ref(shadow)
            if w == insert:
                replay(known, shadow & self.masks[reply], paid, reply)
                return
            for _, t in self.failures(shadow, BIT[w]):
                if t & known:
                    replay(t & known, t, paid+1, reply)

        for e, t in self.failures(s, BIT[insert]):
            replay(t, s, 2, e)
        special = {e for e, n in frontier if n > 1}
        require(len(special) == 1, "unexpected residual problem")
        e, = special
        edits, details = self.synthesize(d, e, insert)
        return (dict(trigger=d, alternate=e, repairs=edits),
                dict(height=self.depth(self.root), inserted=insert, states=len(self.heights),
                     frontier=sum(frontier.values()), ambiguous=sum(c for (_, n), c
                                                                 in frontier.items() if n > 1),
                     **details))

    def promises(self, d, e, insert):
        """Reference paths that could solve early under the same priority order.

        At its second move the reference fails e too. Any other reply r
        must precede e and therefore pass the inserted move. In that case
        we check that the reference next proposes the inserted move.
        """
        s = self.masks[d]
        w = self.ref(s)
        require(not self.ok[e] & BIT[w], "reference might accept")
        z = s & self.masks[e]

        def routes(t, path):
            j = self.ref(t)
            yield path, j, t
            if len(path)+1 < LIMIT-2:
                for r, u in self.failures(t, BIT[j]):
                    yield from routes(u, (*path, (j, r)))

        first = ((self.ref(self.root), d),)
        yield from routes(z, (*first, (w, e)))
        for r, t in self.failures(s, BIT[w]):
            if not t & z or not self.ok[r] & BIT[insert]:
                continue
            require(self.ref(t) == insert, "reference cannot be synchronized")
            yield from routes(t & z, (*first, (w, r), (insert, e)))

    def synthesize(self, d, e, insert):
        paths = list(self.promises(d, e, insert))
        tried, answered = defaultdict(int), defaultdict(int)
        compatible = defaultdict(int)
        due = [0]*LIMIT
        for i, (path, final, support) in enumerate(paths):
            bit = 1 << i
            for r in self.masks:
                if self.ok[r] & BIT[final] and support & self.masks[r]:
                    compatible[r] |= bit
            for j, r in path:
                tried[j] |= bit
                answered[j, r] |= bit
            due[len(path)+2] |= bit

        @lru_cache(None)
        def absolute(s, left):
            if left == 0:
                return 0
            options = FULL
            for r, t in self.failures(s, options):
                if options & ~self.ok[r] and not absolute(t, left-1):
                    options &= self.ok[r]
                    if not options:
                        break
            return options

        @lru_cache(None)
        def solve(s, valid, active, left):
            if active & due[LIMIT-left]:
                return 0
            options = valid & absolute(s, left)
            if left == 1 or not active:
                return options
            # No surviving obligation may miss its deadline. A failure r
            # removes every reference route whose winner fails r. If this
            # proposal occurs on such a route, its reply must match too.
            for r, t in self.failures(s, options):
                affected = options & ~self.ok[r]
                mask = active & compatible[r]
                child = valid & self.ok[r]
                if not affected or not mask or solve(t, child, mask, left-1):
                    continue
                for j, used in tried.items():
                    if affected & BIT[j] and mask & used:
                        refined = mask & (~used | answered.get((j, r), 0))
                        if solve(t, child, refined, left-1):
                            affected ^= BIT[j]
                options &= ~affected
                if not options:
                    break
            return options

        visited, policy, edits = set(), set(), {}
        changes = Counter()

        def choose(s, valid, active, left):
            key = s, valid, active, left
            if key in visited:
                return
            visited.add(key)
            options = solve(*key)
            require(options, "unsatisfied deadline")
            j = self.ref(s)
            if not options & BIT[j]:
                def risk(k):
                    return max((t.bit_count() for _, t in self.failures(s, BIT[k])), default=0)
                j = min((IDS[i] for i in bits(options)), key=lambda k: (risk(k), k))
                changes[s] += 1
                require(edits.setdefault(s, j) == j, "incompatible repairs")
            policy.add(s)
            for r, t in self.failures(s, BIT[j]):
                mask = active & compatible[r] & (~tried.get(j, 0) | answered.get((j, r), 0))
                choose(t, valid & self.ok[r], mask, left-1)

        start = (self.masks[d] & self.masks[e], self.ok[d] & self.ok[e], (1 << len(paths))-1, LIMIT-2)
        initial = solve(*start)
        choose(*start)
        # A correction needed in one history overrides the default even in
        # other histories at that state. Prove the resulting policy anew.
        def validate(s, active, left):
            require(left and not active & due[LIMIT-left], "merge missed deadline")
            j = edits.get(s, self.ref(s))
            for r, t in self.failures(s, BIT[j]):
                mask = active & compatible[r] & (~tried.get(j, 0) | answered.get((j, r), 0))
                validate(t, mask, left-1)

        validate(start[0], start[2], start[3])
        details = dict(paths=sorted(Counter(len(p)+1 for p, _, _ in paths).items()),
                       choices=[IDS[i] for i in bits(initial)], visited=len(visited),
                       decisions=len(policy), changed=sum(changes.values()),
                       subproblems=solve.cache_info().currsize)
        solve.cache_clear()
        absolute.cache_clear()
        return [[list(bits(s)), edits[s]] for s in sorted(changes)], details


def fit_guard():
    learned, log = fit()
    require(learned == load(), "learned prior mismatch")
    late = transfer([0]*75, log["stages"][-1]["counts"])
    first, report = Planner(Prior((2,)*75), learned).compile()
    second, other = Planner(late, learned).compile()
    require(first == second, "distinct compilers required")
    return (dict(**first, late_gain=late.mass.index(3), late_loss=late.mass.index(1)),
            dict(uniform=report, late=other))


if __name__ == "__main__":
    model, summary = fit_guard()
    if sys.argv[1:] == ["--json"]:
        print(pack([model, summary]).decode(), end="")
    else:
        require(not sys.argv[1:] and pack(model) == MODEL.read_bytes() and
                pack(summary) == REPORT.read_bytes(), "compiled guard changed")
        print("Compiled guard", model)
        print("Fitting details", summary)
