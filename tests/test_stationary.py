"""Check state identity, joins and final cost against direct block arithmetic."""
from itertools import combinations_with_replacement
from random import Random
from unittest import TestCase
from algofoundry.rice_stationary import Stationary,capacity
from algofoundry.rice_summary import counts
from verification.rice_states import direct


def raw(row,n,b,joint):
    q=[sum(x>>j for x in row) for j in range(b+1)]
    v=[q[j]-q[j+1] for j in range(b)]
    k=next(j for j,z in enumerate(v) if z<=n)
    return k,tuple(v[k:b-1]),q[k] if joint else None


class StationaryTests(TestCase):
    def test_exhaust_small(self):
        for n,b in ((1,1),(1,5),(2,2),(3,3),(5,2),(4,3),(2,5)):
            for joint in (False,True):
                book=Stationary(n,b,joint=joint)
                by_id={}
                states={():0}
                for t in range(n+1):
                    for row in combinations_with_replacement(range(1<<b),t):
                        if row:
                            states[row]=book.join(states[row[:-1]],book.one(row[-1]))
                        code=states[row]
                        self.assertEqual(code,book.encode(*book.decode(code)))
                        expected=raw(row,n,b,joint)
                        self.assertEqual(by_id.setdefault(code,expected),expected)
                        for j in range(t+1):
                            self.assertEqual(book.join(states[row[j:]],states[row[:j]]),code)
                        cost,k=direct(row+(0,)*(n-t),b)
                        self.assertEqual(book.finish(code),(k,cost) if joint else k)
                self.assertEqual(sorted(by_id),list(range(book.width)))
                self.assertEqual(len(set(by_id.values())),book.width)

    def test_wide_alphabet_and_random_trees(self):
        rng=Random(642808)
        for n,b in ((2,129),(5,48),(9,15),(64,16),(64,64),(19,1),(7,9)):
            for joint in (False,True):
                book=Stationary(n,b,joint=joint)
                for _ in range(48):
                    row=[rng.getrandbits(rng.randrange(1+b)) for i in range(n)]
                    items=[book.one(x) for x in row]
                    self.assertEqual(book.one(0),0)
                    sequential=0
                    for v in items:
                        sequential=book.join(sequential,v)
                    while len(items)>1:
                        rng.shuffle(items)
                        items.append(book.join(items.pop(),items.pop()))
                    self.assertEqual(sequential,items[0])
                    cost,k=direct(row,b)
                    self.assertEqual(book.finish(sequential),(k,cost) if joint else k)
                    code=rng.randrange(book.width)
                    self.assertEqual(code,book.encode(*book.decode(code)))

    def test_one_bit_bound(self):
        for n in range(2,25):
            for b in range(1,13):
                maximum=tuple(map(max,zip(*(counts(n,b,t) for t in range(n)))))
                for joint,x in enumerate(maximum):
                    full=capacity(n,b,joint=bool(joint))
                    self.assertLessEqual(x,full)
                    self.assertLessEqual(full,2*x)
        self.assertEqual(capacity(64,16,joint=False),3980441)
        self.assertEqual(capacity(64,16,joint=True),4340110)
        b=10**8
        self.assertEqual(capacity(64,b,joint=True),4340110+(b-16)*359670)
        self.assertEqual(capacity(2,3,joint=True),14)
        self.assertEqual(2*counts(2,3,1)[1],14)
