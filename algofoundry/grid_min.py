"""Count and locate minimum weighted depth inside arbitrary grid rectangles.

Build once from signed range additions. Queries may arrive individually
afterwards. Coordinates and public endpoints are inclusive, zero based.
All internal intervals, except slab-index pairs in _Clip, are half-open.
"""

from bisect import bisect_left, bisect_right
from typing import NamedTuple


class Best(NamedTuple):
    value: int
    count: int
    x: int
    y: int


def union(a, b):
    """Minimum summary of a disjoint union."""
    if a.value != b.value:
        return a if a.value < b.value else b
    if a.x > b.x or (a.x == b.x and a.y > b.y):
        a, b = b, a
    return Best(a.value, a.count+b.count, a.x, a.y)


def _product(horizontal, vertical):
    return Best(horizontal.value+vertical.value, horizontal.count*vertical.count,
                horizontal.x, vertical.y)


def _shift(item, amount):
    if not amount:
        return item
    return Best(item.value+amount, item.count, item.x, item.y)


def _least_index(bits):
    return (bits & -bits).bit_length()-1


class _Range:
    """Constant-time minimum with multiplicity over a list in x order.

    Two monotone masks per position give the first and last minimum in
    any subinterval of its block. Contributions at tied positions are
    linked by a cumulative count. Whole blocks use a disjoint sparse table.
    """
    __slots__ = ("rows", "step", "early", "late", "mass", "levels")

    def __init__(self, rows):
        self.rows = rows
        n = len(rows)
        if n == 1:
            return
        self.step = step = n.bit_length()
        self.early, self.late, self.mass = early, late, mass = [], [], []
        blocks = []
        for base in range(0, n, step):
            end = min(base+step, n)
            a = b = 0
            for i in range(base, end):
                v = rows[i].value
                total = rows[i].count
                while a:
                    j = a.bit_length()-1
                    if rows[base+j].value <= v:
                        if rows[base+j].value == v:
                            total += mass[base+j]
                        break
                    a ^= 1 << j
                while b:
                    j = b.bit_length()-1
                    if rows[base+j].value < v:
                        break
                    b ^= 1 << j
                a |= 1 << (i-base)
                b |= 1 << (i-base)
                early.append(a)
                late.append(b)
                mass.append(total)
            blocks.append(self._small(base, end))
        self.levels = [blocks]
        # At level k the cut falls after the first 2**k entries in
        # each aligned group. Store suffixes on its left, prefixes on its right.
        size = len(blocks)
        for k in range(1, (size-1).bit_length()):
            half = 1 << k
            out = blocks.copy()
            for mid in range(half, size, 2*half):
                for i in range(mid-2, mid-half-1, -1):
                    out[i] = union(blocks[i], out[i+1])
                for i in range(mid+1, min(size, mid+half)):
                    out[i] = union(out[i-1], blocks[i])
            self.levels.append(out)

    def _small(self, start, end):
        if end-start == 1:
            return self.rows[start]
        a = start % self.step
        i = start+_least_index(self.early[end-1] >> a)
        j = start+_least_index(self.late[end-1] >> a)
        r = self.rows[i]
        if i == j:
            return r
        return Best(r.value, self.mass[j]-self.mass[i]+r.count, r.x, r.y)

    def get(self, start, end):
        if end-start == 1:
            return self.rows[start]
        step = self.step
        i, j = start//step, (end-1)//step
        if i == j:
            return self._small(start, end)
        ans = union(self._small(start, (i+1)*step), self._small(j*step, end))
        i += 1
        j -= 1
        if i == j:
            return union(ans, self.levels[0][i])
        if i < j:
            v = self.levels[(i ^ j).bit_length()-1]
            return union(ans, union(v[i], v[j]))
        return ans


class _Clip(NamedTuple):
    # Inclusive slab indices. For each endpoint slab, summarize the
    # strict ancestors' sum over the x positions actually in the query.
    i: int
    j: int
    first: Best
    last: Best


class _Link:
    """Translate slab indices along an edge by a linear merge."""
    __slots__ = ("child", "up", "down")

    def __init__(self, parent, child):
        self.child = child
        self.up = up = []
        self.down = down = []
        j = 0
        for i in range(len(parent.xs)-1):
            if parent.xs[i] == child.xs[j]:
                up.append(i)
                j += 1
            down.append(j-1)
        up.append(len(down))


class _Node:
    __slots__ = ("low", "high", "xs", "local", "inside", "links", "rows", "shifts")

    def __init__(self, ys, left, right, width, events):
        # Each event is seen at most twice per boundary and per level.
        self.low, self.high = ys[left], ys[right]
        self.xs = [0]
        self.local = []
        self.inside = []
        mid = (left+right)//2
        lower, upper = [], []
        delta = 0
        for x, y, t, weight in events:
            if x != self.xs[-1]:
                self.xs.append(x)
                self.local.append(delta)
            if y <= self.low and t >= self.high:
                delta += weight
            else:
                if y < ys[mid]:
                    lower.append((x, y, t, weight))
                if t > ys[mid]:
                    upper.append((x, y, t, weight))
        if self.xs[-1] != width:
            self.xs.append(width)
            self.local.append(delta)
        if right-left == 1:
            self.links = ()
            self.inside = [Best(v, self.high-self.low, 0, self.low) for v in self.local]
        else:
            a = _Link(self, _Node(ys, left, mid, width, lower))
            b = _Link(self, _Node(ys, mid, right, width, upper))
            self.links = (a,b)
            for i, v in enumerate(self.local):
                best = union(a.child.inside[a.down[i]], b.child.inside[b.down[i]])
                self.inside.append(_shift(best, v))

    def complete(self, above):
        # Strict ancestors add an x-dependent constant across this y span.
        self.rows = _Range([_product(h, v) for h, v in zip(above, self.inside, strict=True)])
        self.shifts = _Range([_shift(h, d) for h, d in zip(above, self.local, strict=True)])
        for link in self.links:
            up = link.up
            link.child.complete([self.shifts.get(a,b) for a,b in zip(up,up[1:])])

    def projected(self, clip, left, right):
        """Horizontal summary on the clipped inclusive parent slab range."""
        i, j, first, last = clip
        if left == i:
            result = _shift(first, self.local[i])
            left += 1
        else:
            result = None
        if left <= right and right == j:
            v = _shift(last, self.local[j])
            result = v if result is None else union(result, v)
            right -= 1
        if left <= right:
            v = self.shifts.get(left, right+1)
            result = v if result is None else union(result, v)
        return result

    def coarsen(self, clip, link):
        a = link.down[clip.i]
        b = link.down[clip.j]
        if a == b:
            v = self.projected(clip, clip.i, clip.j)
            return _Clip(a, a, v, v)
        return _Clip(a, b, self.projected(clip, clip.i, link.up[a+1]-1),
                     self.projected(clip, link.up[b], clip.j))

    def find(self, clip, y0, end):
        i, j, first, last = clip
        if y0 <= self.low and end >= self.high:
            result = _product(first, self.inside[i])
            if i < j:
                result = union(result, _product(last, self.inside[j]))
            if i+1 < j:
                result = union(result, self.rows.get(i+1, j))
            return result
        if not self.links:
            # A query can cut the interior of a compressed y cell.
            y = max(y0, self.low)
            size = min(self.high, end)-y
            return _product(self.projected(clip, i, j), Best(0, size, 0, y))
        best = None
        for link in self.links:
            if link.child.low < end and link.child.high > y0:
                item = link.child.find(self.coarsen(clip, link), y0, end)
                best = item if best is None else union(best, item)
        return best


class Grid:
    """Static additive rectangle index for a width by height integer grid.

    Updates are (left, right, bottom, top, signed_weight). A query returns
    the minimum sum, number of minimizing grid points, and first such (x,y)
    in lexicographic order. The initial value at each point is zero.
    """
    __slots__ = ("width", "height", "root")

    def __init__(self, width, height, updates):
        if type(width) is not int or type(height) is not int or min(width, height) <= 0:
            raise ValueError("invalid dimensions")
        self.width, self.height = width, height
        ys = [0, height]
        events = []
        for a, b, c, d, v in updates:
            self._check(a, b, c, d)
            if type(v) is not int:
                raise ValueError("non-integral weight")
            if v:
                ys.extend((c, d+1))
                events.append((a, c, d+1, v))
                events.append((b+1, c, d+1, -v))
        # Use a comparison sort even for adversarial integer coordinates.
        ys.sort()
        cuts = [ys[0]]
        cuts.extend(y for i,y in enumerate(ys[1:],1) if y != ys[i-1])
        events.sort()
        self.root = root = _Node(cuts, 0, len(cuts)-1, width, events)
        root.complete([Best(0, b-a, a, 0) for a, b in zip(root.xs, root.xs[1:])])

    def _check(self, a, b, c, d):
        if (any(type(z) is not int for z in (a,b,c,d)) or
                not (0 <= a <= b < self.width and 0 <= c <= d < self.height)):
            raise ValueError("invalid closed rectangle")

    def query(self, x0, x1, y0, y1):
        self._check(x0, x1, y0, y1)
        xs = self.root.xs
        i = bisect_right(xs, x0)-1
        j = bisect_left(xs, x1+1)-1
        left = Best(0, min(x1+1, xs[i+1])-x0, x0, 0)
        a = max(x0, xs[j])
        right = Best(0, x1+1-a, a, 0)
        return self.root.find(_Clip(i, j, left, right), y0, y1+1)
