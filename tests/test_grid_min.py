"""Brute force, arbitrary coordinates, all boundary clips, and operation counts."""
from itertools import combinations_with_replacement, product
from random import Random
from unittest import TestCase

from algofoundry.grid_min import Best, Grid, _Range


def naive(width, height, additions):
    field = [[0]*height for _ in range(width)]
    for a,b,c,d,w in additions:
        for x in range(a, b+1):
            for y in range(c, d+1):
                field[x][y] += w

    def answer(a,b,c,d):
        cells = [(field[x][y], x, y) for x in range(a,b+1) for y in range(c,d+1)]
        v, x, y = min(cells)
        return Best(v, sum(t==v for t,_,_ in cells), x, y)
    return answer


def random_query(w,h,rng):
    return (*sorted(rng.choices(range(w), k=2)), *sorted(rng.choices(range(h), k=2)))


class GridTests(TestCase):
    def test_block_rmq_with_ties(self):
        rng = Random(720378)
        for n in (1,2,3,5,8,9,20,31,32,33,75,128,247,544,1537,4017):
            for m in (1,2,41):
                a = [Best(rng.randrange(m), rng.randrange(1,987), i, rng.randrange(7)) for i in range(n)]
                data = _Range(a)
                for _ in range(128):
                    x,y = sorted(rng.sample(range(n+1),2))
                    row = a[x:y]
                    v = min(r.value for r in row)
                    b = next(t for t in row if t.value==v)
                    self.assertEqual(data.get(x,y), b._replace(count=sum(t.count for t in row if t.value==v)))

    def test_every_query(self):
        rng = Random(73673)
        for w,h in ((1,1), (1,7), (8,1), (6,5), (9,7)):
            for n in (0,1,2,4,7,15,32,61):
                rows = [(*random_query(w,h,rng),rng.randrange(-4,5)) for _ in range(n)]
                g, reference = Grid(w,h,rows), naive(w,h,rows)
                for x,y in product(combinations_with_replacement(range(w),2),
                                   combinations_with_replacement(range(h),2)):
                    self.assertEqual(g.query(*x,*y), reference(*x,*y))

    def test_overlapping_and_thin_rectangles(self):
        rng = Random(35762)
        w,h = 67,46
        for _ in range(22):
            rows = []
            for j in range(rng.randrange(30,240)):
                a,b,c,d = random_query(w,h,rng)
                if j % 4 == 0:
                    c,d = 0,h-1
                elif j % 4 == 1:
                    a,b = 0,w-1
                elif j % 4 == 2:
                    c = d
                rows.append((a,b,c,d, rng.randrange(-3,4)))
            g, reference = Grid(w,h,rows), naive(w,h,rows)
            for _ in range(180):
                p = random_query(w,h,rng)
                self.assertEqual(g.query(*p), reference(*p), p)

    def test_large_uneven_cells(self):
        m = 1 << 112
        data = [(11,m-5,0,m-1,9), (12,m-4,0,m-1,-9),
                (0,m-1,m//4,m//2,-9), (m-4,m-4,0,m-1,9)]
        g = Grid(m,m,data)
        self.assertEqual(g.query(0,m-1,0,m-1),Best(-9,(m-1)*(m//4+1),0,m//4))
        self.assertEqual(g.query(546,m-65536,m//4+100,m//2-200),
                         Best(-9,(m-65536-545)*(m//4-299),546,m//4+100))
        self.assertEqual(g.query(11,11,0,m//2), Best(0,m//4+1,11,m//4))

    def test_bad_rectangles(self):
        g = Grid(10,9,[])
        for p in ((0,0,-1,1), (1,1,1,9), (4,3,0,0), (1,10,1,1), (True,2,1,1)):
            with self.assertRaises(ValueError):
                g.query(*p)
            with self.assertRaises(ValueError):
                Grid(10,9,[(*p,1)])

    def test_depth_maximum(self):
        self.assertEqual(-Grid(1,1,[(0,0,0,0,-7)]).query(0,0,0,0).value, 7)
        rows = [(1,3,2,7,1), (1,2,1,5,1)]
        v = Grid(9,8,[(a,b,c,d,-weight) for a,b,c,d,weight in rows]).query(0,8,0,7)
        self.assertEqual((-v.value, v.count, v.x, v.y), (2,8,1,2))

    def test_operation_counts(self):
        from unittest.mock import patch
        from algofoundry.grid_min import _Node
        rng = Random(432853)
        for m in (1, 2, 5, 15, 16, 37, 64, 128, 256):
            w = 4*m+9
            rows = [(2*i+1,w-2*i-2,i+1,w-i-2,(-1)**i*(i+1)) for i in range(m)]
            g = Grid(w,w,rows)
            leaves = 2*m+1
            height = (leaves-1).bit_length()
            slabs = tables = nodes = 0
            visit = [g.root]
            while visit:
                v = visit.pop()
                visit.extend(link.child for link in v.links)
                nodes += 1
                slabs += len(v.xs)-1
                for table in (v.rows, v.shifts):
                    if len(table.rows)>1:
                        tables += sum(map(len,table.levels))
            self.assertEqual(nodes, 2*leaves-1)
            self.assertLessEqual(slabs, nodes+2*m*(1+4*height))
            self.assertLessEqual(tables, 4*slabs)
            events = [0,0,0]
            def count(fn, index):
                def wrapped(*args):
                    events[index] += 1
                    return fn(*args)
                return wrapped
            with (patch.object(_Node, "find", count(_Node.find,0)),
                  patch.object(_Node, "coarsen", count(_Node.coarsen,1)),
                  patch.object(_Range, "get", count(_Range.get,2))):
                for _ in range(37):
                    events[:] = [0,0,0]
                    g.query(*random_query(w,w,rng))
                    calls, moves, reads = events
                    self.assertEqual(moves, calls-1)
                    self.assertLessEqual(calls, 1+4*height)
                    self.assertLessEqual(reads, 3*calls-2)
