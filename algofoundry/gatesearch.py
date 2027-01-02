"""Search within a learned program dictionary using only certified eliminations."""
from dataclasses import dataclass

from algofoundry.gatecodec import ensure, fit, possible, shape

REGULAR = (0, 8, 16, 24, 32, 40, 48, 56, 63)


def stats(y, h, sample):
    """Endpoint chord residuals. The range gives a score, not a proof of optimality."""
    a = 64*y[0]-h[0]
    z = 64*y[63]-h[63]-a
    lo = hi = 0
    for t in sample:
        q = 63*(64*y[t]-h[t]-a)-z*t
        lo, hi = min(lo, q), max(hi, q)
    return hi-lo, max(hi, -lo)


def sparse_fit(y, h, sample):
    """Find the exact width on sampled points only. Cost is tracked separately."""
    left, right = -32768, 32768
    best = 1 << 30
    z = [(i, 64*y[i]-h[i]) for i in sample]
    while left < right:
        b = (left+right)//2
        d = [v-b*i for i, v in z]
        u, l = max(d), min(d)
        best = min(best, u-l)
        if d.index(u) > d.index(l):
            left = b+1
        else:
            right = b
    return best


@dataclass(frozen=True)
class TileSearch:
    library: tuple
    sample: tuple = REGULAR
    order: str = "chord"
    weights: tuple = ()

    def rank(self, y):
        if self.order == "tree":
            from algofoundry.gaterank import order
            ensure(self.weights and self.sample == REGULAR, "incomplete risk model")
            return order(y, self.library, self.weights)
        if self.order == "fixed":
            return list(range(len(self.library)))
        if self.order == "sample":
            key = lambda i: sparse_fit(y, shape(self.library[i]), self.sample)
        elif self.order == "chord":
            key = lambda i: stats(y, shape(self.library[i]), self.sample)
        else:
            raise ValueError("unknown ranker")
        return sorted(range(len(self.library)), key=key)

    def search(self, y):
        """Evaluate a new proposal or reuse the obstructions found so far.

        Only actual calls to the full 64-point optimization oracle count as
        fits. Label the other work explicitly when comparing wall time.
        """
        passes = self.rank(y)
        candidates = set(passes)
        best = 17
        proof, observed, calls = [], set(), []
        for j in passes:
            if j not in candidates:
                continue
            answer = fit(y, shape(self.library[j]))
            price = min(16, answer.width)
            candidates.remove(j)
            if price < best:
                best, pick = price, (j, answer)
            for a, b in answer.pairs:
                if a == b:
                    continue
                pair = min(a, b), max(a, b)
                if pair not in observed:
                    proof.append(pair)
                    observed.add(pair)
            before = len(candidates)
            if best == 0:
                candidates.clear()
            else:
                cap = best-1
                candidates = {i for i in candidates
                              if possible(y, shape(self.library[i]), proof, cap)}
            calls.append([j, price, before-len(candidates), [list(p) for p in answer.pairs],
                          len(self.library)*len(self.sample)+64*(len(calls)+1)])
            if not candidates:
                break
        ensure(not candidates and best <= 16, "incomplete search")
        return pick, calls


def lower_example(y, lib):
    """Reference for interpreting the exact objective on a single tile."""
    return min(16, min(fit(y, shape(pair)).width for pair in lib))


def discover(library, pilot, oracle):
    """A planner that sees the pilot readings and the purchased replies only.

    oracle(j) returns the optimal fit and just the values at its active
    positions. Each answer contributes up to four positions to a shared
    relaxation. All unqueried templates benefit from those constraints.
    """
    observed = dict(pilot)
    ensure(observed and min(observed) >= 0 and max(observed) < 64, "wrong sample")
    remain = list(range(len(library)))
    best, winner, calls = 17, None, []
    work = 0
    while remain:
        sample = sorted(observed)
        work += len(sample)*len(remain)
        bounds = [(sparse_fit(observed, shape(library[j]), sample), j) for j in remain]
        spread, j = min(bounds)
        if calls:
            live = [i for g, i in bounds if g < (64 << (best-1))]
            calls[-1][2] = len(remain)-len(live)
            if not live:
                break
            remain = live
        remain.remove(j)
        answer, values = oracle(j)
        pos = {t for pair in answer.pairs for t in pair}
        ensure(pos == set(values) and len(pos) <= 4, "incorrect certificate interface")
        for k, v in values.items():
            ensure(0 <= k < 64 and observed.get(k, v) == v, "contradictory reply")
        observed.update(values)
        low = min(16, (spread//64).bit_length())
        cost = min(16, answer.width)
        ensure(low <= cost and low < best, "invalid lower bound")
        if cost < best:
            best, winner = cost, (j, answer)
        calls.append([j, cost, 0, [list(p) for p in answer.pairs],
                      work+64*(len(calls)+1)])
        if low == cost:
            calls[-1][2] = len(remain)
            break
        ensure(len(observed) > len(sample), "no new constraints")
    ensure(winner is not None and len(calls) <= 65-len(pilot), "invalid termination")
    ensure(sum(1+v[2] for v in calls) == len(library), "missing alternatives")
    return winner, calls, work


def refine(y, library, initial=REGULAR):
    def submit(j):
        result = fit(y, shape(library[j]))
        return result, {i: y[i] for pair in result.pairs for i in pair}
    return discover(library, {i: y[i] for i in initial}, submit)
