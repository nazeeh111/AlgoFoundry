"""Check complete label acquisition by both paths of a finite-matrix argument.

Independent construction in library order and transposed binary elimination.
No calls into the compiler, policy, fitting code or training examples.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.quiet_balance import IDX, NAMES, members
from verification.quiet_game import (
    PRIVATE, accepts, check, concrete, load, potential, solutions,
)
from verification.routed_quiet import pack

MODEL = Path("model/quiet-acquire.zlib")
DIGEST = "3f62c12242fe51530810967244f6aa2bc188942a08ec936f82544f982b37249b"
REPORT = Path("results/routed/acquire-proof.json")


def lower():
    """A star of nine physically realized changes with disjoint obligations."""
    base = [(7, 14), (3, 14), (3, 7, 14), (3, 6), (3, 6, 11, 14), (3, 10, 13)]
    add = [(9, 13, 14), (3, 10, 14), (10, 13)]
    ds = concrete(base)
    hits = solutions(ds)
    check(hits != 0, "unsolved center")
    removed, spoiled = [], []
    for i in range(len(base)):
        sub = concrete(base[:i]+base[i+1:])
        check(sub < ds and solutions(sub) != hits, "unnecessary deletion")
        removed.append(ds-sub)
    check(all(not x & y for x, y in combinations(removed, 2)), "shared failed reply")
    for group in add:
        sup = concrete([*base, group])
        mask = solutions(sup)
        check(ds < sup and mask and mask != hits, "unnecessary addition")
        spoiled.append(hits ^ mask)
    check(all(not x & y for x, y in combinations(spoiled, 2)), "shared acceptance")
    return dict(base=base, add=add, failed=[sorted(q) for q in removed],
                changed=[sorted(NAMES[i] for i in members(x)) for x in spoiled],
                accepted=sorted(NAMES[i] for i in members(hits)))


class Audit:
    """The 347 representatives are sorted by program identifier.

    An entry in support[d] makes d possible if the row is correct.
    An entry in wrong[d] makes that row actually fail the inequality.
    The two masks are disjoint. The gap between them is intentional.
    """
    def __init__(self, policy):
        envelope = {}
        for identifier in sorted(NAMES):
            envelope.setdefault(potential(PRIVATE[IDX[identifier]]), []).append(identifier)
        self.names = [group[0] for group in envelope.values()]
        self.clusters = list(envelope.values())
        rows = (1 << len(envelope))-1
        self.full = rows
        self.dirs = sorted(set().union(*envelope))
        self.cols = sum(1 << d for d in self.dirs)
        self.support, self.wrong = {}, {}
        self.allow = [sum(1 << d for d in mask) for mask in envelope]
        self.fail = [0]*len(self.names)
        for d in self.dirs:
            ok = accepts(d)
            self.support[d] = sum(1 << i for i, group in enumerate(envelope) if d in group)
            bad = sum(1 << i for i, j in enumerate(self.names) if not ok >> IDX[j] & 1)
            self.wrong[d] = bad
            check(not bad & self.support[d], "failed possible direction")
            for i in members(bad):
                self.fail[i] |= 1 << d
        check(all(self.fail) and (len(envelope), len(self.dirs)) == (347, 197),
              "initial constant row or wrong dimensions")
        self.edits = {(int(r, 16), int(c, 16), b): j for r, c, b, j in policy}
        check(len(policy) == len(self.edits) == 168, "unexpected override count")

    @lru_cache(maxsize=32768)
    def clean(self, rows, cols):
        while True:
            clear = rows
            relevant = 0
            for d in members(cols):
                bad = self.wrong[d]
                if rows & bad:
                    clear &= ~bad
                    relevant |= 1 << d
            if not clear:
                return rows, relevant
            rows ^= clear
            cols = sum(1 << d for d in members(relevant) if not clear & ~self.support[d])

    def direct(self, rows, cols):
        """Uncached mathematical definition, with no ordering of answer branches."""
        active = list(members(rows))
        cuts = {d: rows & self.support[d] for d in members(cols)}
        losses = {i: cols & self.fail[i] for i in active}
        caps = {}
        for y in set(cuts.values()):
            caps[y] = len({losses[j] for j in members(y)})

        def score(i):
            yes = {self.allow[i] & loss for loss in losses.values()}
            no = max(caps[cuts[r]] for r in members(losses[i]))
            a, b = len(yes-{0}), no
            return max(a, b), a+b, i

        return min(active, key=score)

    def representative(self, rows, cols, cap):
        hit = self.edits.get((rows, cols, cap))
        return self.direct(rows, cols) if hit is None else hit

    @lru_cache(maxsize=65536)
    def rank(self, rows, cols):
        """Column rank over the two-element field, using lowest pivot first."""
        pivots = {}
        for d in members(cols):
            v = rows & self.wrong[d]
            while v:
                bit = v & -v
                if bit not in pivots:
                    pivots[bit] = v
                    break
                v ^= pivots[bit]
        return len(pivots)

    def verify(self):
        seen = set()
        edits = set()
        stats = Counter()

        def check_state(r, c, b):
            r, c = self.clean(r, c)
            key = r, c, b
            if key in seen:
                return
            seen.add(key)
            if not r:
                stats["empty"] += 1
                return
            check(b > 0 and c, "exceeded cap")
            if self.rank(r, c) <= b:
                stats["rank"] += 1
                return
            stats["expanded"] += 1
            j = self.representative(r, c, b)
            check(r >> j & 1 and self.fail[j] & c, "query not informative")
            if key in self.edits:
                edits.add(key)
                check(j != self.direct(r, c), "unneeded override")
            check_state(r, c & self.allow[j], b-1)
            # Take maximal children directly via the strict subset order.
            children = {r & self.support[d] for d in members(self.fail[j] & c)}
            chosen = {v for v in children if v and not any(v != w and v & w == v for w in children)}
            check(all(not v or any(v & w == v for w in chosen) for v in children),
                  "not every negative is covered")
            for y in chosen:
                check(y < r and not y >> j & 1, "no strict reduction")
                stats["negative_edges"] += 1
                check_state(y, c, b-1)

        check_state(self.full, self.cols, 16)
        check(edits == self.edits.keys(), "unvisited correction")
        check(stats["expanded"] == 20452, "proof size")
        root = self.rank(self.full, self.cols)
        check(root == 175, "root rank")
        self.rank.cache_clear()
        self.clean.cache_clear()
        return dict(stats=stats, rank=root, edits=len(edits), checked=len(seen))


def certificate():
    return dict(lower=lower(), upper=Audit(load(MODEL, DIGEST)).verify())


if __name__ == "__main__":
    info = certificate()
    if sys.argv[1:] == ["--json"]:
        print(pack(info).decode(), end="")
    else:
        check(not sys.argv[1:] and pack(info) == REPORT.read_bytes(), "proof changed")
        print("Nine necessary, sixteen sufficient", info["upper"])
