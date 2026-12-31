"""Independent counter updates, shortest-depth ranking and one-step proposal checks."""
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import zlib

from verification.field_sensor import DICTIONARY
from verification.quiet_balance import IDX, NAMES as IDS_LEX, universe
from verification.quiet_game import DELTA, UNIVERSE, accepts, check, read, solutions
from verification.quiet_guard import move
from verification.quiet_orders import primaries
from verification.quiet_panel import NAMES as OLD, FAMILIES as SOURCES
from verification.quiet_prior import ACTIONS, lessons
from verification.routed_quiet import pack, read as course

IDS = tuple(sorted(IDS_LEX))
BIT = {j: 1 << IDX[j] for j in IDS}
STAGES = ("plain", "signed", "pair", "field", "latest", "symbolic", "pooled", "permuted")
PRIOR = ("uniform", "late", "learned", "guard_uniform", "guard_late")
DEPTH = ("depth_trained", "depth_frequency")
NAMES = (*OLD, *DEPTH, *PRIOR, *STAGES, "unplanned", "archive", "clean_pool", "fixed_open")


def data():
    signed = [(10000*n+i, tuple(DICTIONARY[d] for d in ds))
              for n, stage in enumerate(lessons(course()[1]), 2) for i, ds in stage]
    panel = {name: [] for name in SOURCES}
    for i, row, include in primaries():
        if include:
            panel[row["book"]["key"][0]].append((i, row["feedback"]))
    return [signed, *panel.values()]


def ranking():
    tasks = data()
    sizes = [len(block) for block in tasks]
    check(sizes == [254, 5, 11, 7, 19], "source sizes")
    records = json.loads(zlib.decompress(Path("results/routed/field-fit.zlib").read_bytes()))
    archive, counts = [], []
    for group, updates in zip(tasks, records, strict=True):
        fits = []
        for (i, ds), (identifier, good) in zip(group, updates, strict=True):
            yes = solutions(ds)
            check(identifier == i and int(good, 16) == sum(1 << k for k, j in enumerate(IDS)
                                                         if yes & BIT[j]), "training replay")
            fits.append(yes)
            if yes:
                archive.append((frozenset(ds), yes))
        counts.append([sum(bool(x & BIT[j]) for x in fits) for j in IDS])
    expected = pack(dict(sizes=sizes, counts=counts))
    check(zlib.decompress(Path("model/quiet-field.zlib").read_bytes()) == expected, "weights")

    def key(tag, j):
        k = IDS.index(j)
        if tag == "permuted":
            k = (k+1) % len(IDS)
        old, *recent = (g[k] for g in counts)
        if tag == "plain":
            return j
        if tag == "signed":
            return -old, j
        if tag == "latest":
            return -recent[-1], j
        if tag in ("pooled", "clean_pool"):
            return -sum(recent), -old if tag == "pooled" else 0, j
        stop = 2 if tag == "pair" else 4
        terms = recent[:stop]
        low = min(Fraction(v, n) for v, n in zip(terms, sizes[1:stop+1], strict=True))
        return -low, -sum(terms), -old if tag != "symbolic" else 0, j

    ranks = {tag: sorted(IDS, key=lambda j: key(tag, j)) for tag in (*STAGES, "clean_pool")}
    return ranks, archive


def optimum():
    """Compute the shortest safe depth in the verifier's lexicographic indexing."""
    _, _, masks = universe()
    rows = sorted([(m, accepts(d)) for d, m in masks.items() if accepts(d) != UNIVERSE],
                  key=lambda pair: (-pair[0].bit_count(), pair[1].bit_count()))

    @lru_cache(None)
    def union(s):
        out = UNIVERSE
        for family, ok in rows:
            if s & family:
                out &= ok
                if not out:
                    break
        return out

    @lru_cache(None)
    def possible(s, b):
        if b == 1:
            return union(s)
        allowed = UNIVERSE
        for family, ok in rows:
            if s & family and allowed & ~ok and not possible(s & family, b-1):
                allowed &= ok
                if not allowed:
                    break
        return allowed

    @lru_cache(None)
    def shortest(s):
        check(s != 0, "already refuted")
        return next((b, possible(s, b)) for b in range(1, 8) if possible(s, b))

    return shortest


def ranked(order, mask):
    return next(j for j in order if BIT[j] & mask)


class ControllerAudit:
    def __init__(self):
        self.ranks, self.archive = ranking()
        self.opt = optimum()
        self.menu, self.root, self.masks = universe()
        table = read()[0]
        by_word = {ACTIONS[j]: j for j in IDS}
        check([by_word[tuple(w)] for w in table["menu"]] == list(self.menu), "envelope order")
        self.deployed = {"depth_"+tag: {int(s, 16): by_word[tuple(w)] for s, _, w in block}
                         for tag, block in table["policies"].items()}

    def validate(self, source):
        for a, order in self.ranks.items():
            active = {}
            todo = [self.root]
            for s in todo:
                if s in active:
                    continue
                b, choices = self.opt(s)
                j = ranked(order, choices)
                active[s] = (b, j)
                for d, u in self.masks.items():
                    if s & u and not BIT[j] & accepts(d):
                        check(self.opt(s & u)[0] < b, "unbounded policy")
                        todo.append(s & u)
            check(source[a] == [len(active), sha256(pack(sorted(active.items()))).hexdigest()],
                  "decision table differs")

    def adaptive(self, tag, path):
        s, known = self.root, UNIVERSE
        failed = set()
        for k, (j, r) in enumerate(path):
            check(known if tag == "unplanned" else s, "submission after refutation")
            if tag == "unplanned":
                target = ranked(self.ranks["field"], known)
            elif tag in DEPTH:
                target = self.deployed[tag][s]
            else:
                choices = self.opt(s)[1]
                if tag == "fixed_open":
                    target = ranked(self.ranks["field" if k == 0 else "plain"], choices)
                elif tag == "archive":
                    matches = [(len(failed & ds), -subset.bit_count(), -ranked(IDS, subset & choices))
                               for ds, subset in self.archive if ds & failed and subset & choices]
                    target = -max(matches)[2] if matches else ranked(self.ranks["field"], choices)
                else:
                    target = ranked(self.ranks[tag], choices)
            check(target == j, ("wrong planned move", tag, k, target, j))
            if r is not None:
                known &= accepts(r)
                failed.add(r)
                s &= self.masks.get(r, 0)
        return known if tag == "unplanned" else s

    def greedy(self, tag, path):
        loss = 26 if tag == "learned" else 39 if tag.endswith("late") else 0
        guarded = tag.startswith("guard_") and path[0][1] == 280
        changes = {(5, 40): 11345, (5, 19, 40): 11345, (58, 69): 14514, (40, 58, 69): 11345}
        real = shadow = self.root
        for k, (j, r) in enumerate(path):
            check(real != 0, "submission after refutation")
            target = move(real, loss)
            if guarded and k == 1:
                target = move(real, 26)
            elif guarded and k >= 2:
                e = path[1][1]
                if e == 576:
                    target = changes.get(tuple(i for i in range(75) if real >> i & 1), target)
                elif k == 6:
                    check(real.bit_count() == 1, "missing singleton")
                    target = self.menu[real.bit_length()-1]
                else:
                    if move(shadow, loss) == 8444:
                        shadow &= self.masks[e]
                    target = move(shadow, loss)
            check(target == j, ("wrong greedy move", tag, k))
            if r is not None:
                real &= self.masks.get(r, 0)
                if not guarded or k != 1:
                    shadow &= self.masks.get(r, 0)
        return real

    def check_run(self, tag, path, status):
        check(path and all(d is not None for _, d in path[:-1]), "missing or extra payment")
        live = self.greedy(tag, path) if tag in PRIOR else self.adaptive(tag, path)
        cap = 8 if tag in ("late", "uniform", "unplanned") else 7
        check(0 < len(path) <= cap, "budget violation")
        expected = "solved" if path[-1][1] is None else "limit" if live else "refuted"
        check(status == expected and (status != "limit" or tag == "unplanned" and len(path) == 8),
              "wrong stop")
