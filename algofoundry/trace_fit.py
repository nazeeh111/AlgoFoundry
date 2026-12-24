"""Exact learning from a partial log of binary search trajectories.

The first knob interpolates two scores at each encountered prefix. A strictly
positive margin selects one, otherwise zero. After a miss the second knob
ranks possible decisions to reverse, with earlier decisions winning ties.
The new continuation follows the first knob again. A one-unit loss is
charged for each failed attempt and the search stops after one success.

Only observed paths are needed. No tree representation is used here.
"""
from bisect import bisect_left
from dataclasses import dataclass
from typing import NamedTuple

LIMIT = 65535
Line = tuple[int, int]
Path = tuple[int, ...]


def value(pair: Line, x: int, top: int) -> int:
    return (top-x)*pair[0] + x*pair[1]


@dataclass(frozen=True, slots=True)
class Trial:
    path: Path
    scores: tuple[Line, ...]
    success: bool
    repair: tuple[Line, ...] = ()

    def __post_init__(self):
        h = len(self.path)
        if (not h or len(self.scores) != h or type(self.success) is not bool
                or any(type(j) is not int or j not in (0, 1) for j in self.path)
                or len(self.repair) != (0 if self.success else h)):
            raise ValueError("invalid observation")
        for line in (*self.scores, *self.repair):
            if len(line) != 2 or any(type(x) is not int for x in line):
                raise ValueError("scores must be pairs of Python integers")


def windows(item: Trial, top: int):
    """First-choice interval and all nonempty single-reversal intervals.

    Change a lower bound only if it is uniquely tight, or an upper bound
    only if it is uniquely tight. This works even if the complete system
    of bounds has empty intersection. A constant false test is a lower
    bound of top+1. All intervals are closed and integral.
    """
    lo = second_lo = 0
    hi = second_hi = top
    left = right = None
    for j, (bit, (a, b)) in enumerate(zip(item.path, item.scores)):
        # At t the required action is taken iff c + d*t >= 0.
        sign = 2*bit-1
        c = sign*top*a-bit
        d = sign*(b-a)
        if d == 0 and c >= 0:
            continue
        if d >= 0:
            v = min(top+1, -(c//d)) if d else top+1
            if v > lo:
                second_lo, lo, left = lo, v, j
            else:
                second_lo = max(second_lo, v)
        else:
            v = max(-1, c//(-d))
            if v < hi:
                second_hi, hi, right = hi, v, j
            else:
                second_hi = min(second_hi, v)
    repairs = []
    if second_lo <= min(lo-1, hi):
        repairs.append((left, second_lo, min(lo-1, hi)))
    if max(hi+1, lo) <= second_hi:
        repairs.append((right, max(hi+1, lo), second_hi))
    return (lo, hi) if lo <= hi else None, repairs


def winners(lines: tuple[Line, ...], top: int):
    """Discrete upper envelope. The smallest index wins an exact tie."""
    hull = []
    best = {}
    for j, (a, b) in enumerate(lines):
        slope = b-a
        if slope not in best or a > best[slope][0]:
            best[slope] = (a, j)
    for slope, (a, j) in sorted(best.items()):
        while hull:
            start, old, u, i = hull[-1]
            # New line needs one extra unit if it loses ties.
            low = -((top*(a-u)-int(j > i))//(slope-old))
            if low > start:
                break
            hull.pop()
        low = low if hull else 0
        if low <= top:
            hull.append((low, slope, a, j))
    out = {}
    end = top
    for low, _, _, j in reversed(hull):
        out[j] = (low, end)
        end = low-1
    return out


class Box(NamedTuple):
    x0: int
    x1: int
    y0: int
    y1: int
    loss: int
    known: int

    def covers(self, x, y):
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1


def encode(records, top=LIMIT):
    """Compile one task's partial log to additive loss and resolution boxes.

    Every observed first failure contributes a strip. A recorded second
    outcome resolves only the overlap of its reversal interval, the first
    strip and the range where that reversal wins. A successful first
    attempt resolves its whole strip immediately.
    """
    if type(top) is not int or top < 1:
        raise ValueError("invalid grid limit")
    size = None
    seen = {}
    trie = {}
    first = []
    second = []
    for r in records:
        if size is None:
            size = len(r.path)
        if size != len(r.path):
            raise ValueError("mixed path lengths")
        if r.path in seen:
            if seen[r.path] != r:
                raise ValueError("inconsistent observation")
            continue
        node = trie
        for bit, line in zip(r.path, r.scores):
            if node.setdefault("score", line) != line:
                raise ValueError("inconsistent scores at shared prefix")
            node = node.setdefault(bit, {})
        seen[r.path] = r
        window, alternatives = windows(r, top)
        if window:
            first.append((*window, r))
        second.extend((j, l, u, r) for j, l, u in alternatives)
    first.sort(key=lambda z: z[0])
    boxes = []
    failed = []
    last = -1
    for l, u, r in first:
        if l <= last:
            raise ValueError("overlapping first observations")
        last = u
        boxes.append(Box(l, u, 0, top, int(not r.success), int(r.success)))
        if not r.success:
            failed.append((l, u, winners(r.repair, top)))
    ends = [u for _, u, _ in failed]
    for j, a, b, r in second:
        k = bisect_left(ends, a)
        while k < len(failed) and failed[k][0] <= b:
            l, u, win = failed[k]
            if j in win:
                boxes.append(Box(max(a, l), min(b, u), *win[j], int(not r.success), 1))
            k += 1
    return boxes


class Minimum(NamedTuple):
    loss: int
    least: int
    most: int
    total: int
    count: int
    x: int
    y: int


def combine(a: Minimum, b: Minimum):
    if a.loss != b.loss:
        return a if a.loss < b.loss else b
    best = a if a.least <= b.least else b
    return Minimum(a.loss, best.least, max(a.most, b.most), a.total+b.total,
                   a.count+b.count, best.x, best.y)


class _Envelope:
    """Segment tree for compressed half-open y intervals and range adds."""
    def __init__(self, cuts):
        self.n = len(cuts)-1
        self.raw = [None]*(4*self.n)
        self.offset = [(0, 0)]*(4*self.n)

        def start(i, lo, hi):
            self.raw[i] = Minimum(0, 0, 0, 0, cuts[hi]-cuts[lo], 0, cuts[lo])
            if hi-lo > 1:
                mid = (lo+hi)//2
                start(2*i, lo, mid)
                start(2*i+1, mid, hi)
        start(1, 0, self.n)

    def add(self, a, b, primary, secondary, i, lo, hi):
        p, s = self.offset[i]
        if a <= lo and hi <= b:
            p += primary
            s += secondary
            self.offset[i] = (p, s)
            if hi-lo == 1:
                v = self.raw[i]
                self.raw[i] = Minimum(p, s, s, v.count*s, v.count, 0, v.y)
                return
        else:
            mid = (lo+hi)//2
            if a < mid:
                self.add(a, b, primary, secondary, 2*i, lo, mid)
            if b > mid:
                self.add(a, b, primary, secondary, 2*i+1, mid, hi)
        v = combine(self.raw[i*2], self.raw[i*2+1])
        self.raw[i] = (Minimum(v.loss+p, v.least+s, v.most+s, v.total+v.count*s,
                              v.count, 0, v.y) if p or s else v)


def minimum(boxes, top=LIMIT):
    """Minimize primary loss. Summarize secondary values over ALL minimizers.

    x,y is the lexicographically first minimizing pair with least secondary
    value. Count and total refer to grid points, not compressed segments.
    """
    if type(top) is not int or top < 1:
        raise ValueError("invalid grid limit")
    events = {0: [], top+1: []}
    cuts = {0, top+1}
    for x, r, y, u, loss, known in boxes:
        if not (0 <= x <= r <= top and 0 <= y <= u <= top):
            raise ValueError("invalid closed rectangle")
        cuts.update((y, u+1))
        events.setdefault(x, []).append((y, u+1, loss, known))
        events.setdefault(r+1, []).append((y, u+1, -loss, -known))
    cuts = sorted(cuts)
    index = {v: i for i, v in enumerate(cuts)}
    env = _Envelope(cuts)
    result = None
    xs = sorted(events)
    for x, r in zip(xs, xs[1:]):
        for y, u, p, s in events[x]:
            env.add(index[y], index[u], p, s, 1, 0, env.n)
        v = env.raw[1]
        slab = Minimum(v.loss, v.least, v.most, v.total*(r-x), v.count*(r-x), x, v.y)
        result = slab if result is None else combine(result, slab)
    return result


def point(boxes, x, y):
    loss = known = 0
    for row in boxes:
        if row.covers(x, y):
            loss += row.loss
            known += row.known
    return loss, known



def observe(book, results, x, y, top, cap=2):
    """Validate the evaluated prefix before updating the task's log.

    Stop requesting trials as soon as more than cap failures are seen.
    The caller must use a lazy iterator to save work on a capped retry.
    """
    before = len(book)
    seen = []
    staged = book.copy()
    reversal = None
    truncated = False
    for r in results:
        if seen:
            if len(seen) > 1 or seen[0].success:
                raise ValueError("excess evaluation")
            rank = seen[0].repair
            reversal = max(range(len(rank)), key=lambda j: value(rank[j], y, top))
        if any(bit != ((value(line,x,top) > 0) ^ (j == reversal))
               for j, (bit, line) in enumerate(zip(r.path, r.scores))):
            raise ValueError("wrong trial path")
        if staged.setdefault(r.path, r) != r:
            raise ValueError("inconsistent replay")
        seen.append(r)
        if len(seen) == 1 and not r.success and cap < 1:
            truncated = True
            break
    if not seen or not truncated and len(seen) != 2-int(seen[0].success):
        raise ValueError("incomplete evaluation")
    boxes = encode(staged.values(), top)
    score, known = point(boxes, x, y)
    if ((not truncated and (score, known) != (sum(not z.success for z in seen), 1))
            or (truncated and score <= cap)):
        raise ValueError("observations disagree with current weights")
    book.update(staged)
    return boxes, len(book)-before


def learn(books, query, top=LIMIT, *, capped=False):
    """Obtain the empirical optimum and settle every optimum tie.

    Each book maps a path to its observation. query(i,x,y) must play the
    proposed two-attempt policy on task i, stopping at success. Already
    observed filters should be served from cache. The result includes
    one row per adaptive batch, followed by a zero-request certificate.

    If capped, test cases with a history of failures first and abandon
    the rest of a batch once its candidate is strictly worse than a
    fully evaluated incumbent. No sampling assumption is required.
    """
    groups = [encode(book.values(), top) for book in books]
    history = []
    upper = 2*len(books)
    while True:
        info = minimum((b for group in groups for b in group), top)
        stats = dict(info._asdict(), requested=0, fresh=0, boxes=sum(map(len, groups)), upper=upper)
        history.append(stats)
        if info.least == len(books):
            return info, history
        order = [i for i, group in enumerate(groups) if not point(group,info.x,info.y)[1]]
        if len(order) != len(books)-info.least or info.loss > upper:
            raise ValueError("inconsistent resolution count or loss")
        if capped:
            def priority(i):
                stored = books[i]
                failures = sum(not r.success for r in stored.values())
                depth = len(next(iter(stored))) if stored else 0
                return -failures, len(stored)-failures, -depth
            order.sort(key=priority)
        running = info.loss
        for i in order:
            old = point(groups[i], info.x, info.y)[0]
            cap = upper-running+old if capped else 2
            results = query(i, info.x, info.y)
            groups[i], count = observe(books[i], results, info.x, info.y, top, cap)
            running += point(groups[i], info.x, info.y)[0]-old
            stats["requested"] += 1
            stats["fresh"] += count
            if capped and running > upper:
                break
        else:
            upper = min(upper, running)
        if not stats["fresh"]:
            raise ValueError("log failed to advance")
