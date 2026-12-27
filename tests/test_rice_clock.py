from itertools import product
from unittest import TestCase
from algofoundry.rice_clock import Sparse,NewCodes,plan
from verification.rice_clock import brute,verify,images
from verification.rice_states import direct


class ZeroTransitions(TestCase):
    def test_cardinalities(self):
        for n,b in ((2,2),(3,3),(5,2),(4,3)):
            p=plan(n,b)
            full,birth=brute(n,b)
            self.assertEqual(p["new"],birth)
            self.assertEqual(p["widths"],full)
            self.assertEqual(verify(p)["unchanged"],sum(birth))
            for t in range(1,n):
                codes=NewCodes(n,b,t)
                self.assertEqual(codes.width,birth[t])
                for key in range(codes.width):
                    self.assertEqual(codes.rank(codes.unrank(key)),key)

    def test_transition_language(self):
        for n,b in ((2,2),(5,2),(3,3)):
            for jump in range(1,n+1):
                f=Sparse(n,b,end=jump-1)
                g=Sparse(n,b,jump) if jump<n else f
                for row in product(range(1<<b),repeat=n):
                    key=f.start()
                    book=f
                    for i,z in enumerate(row[:-1],1):
                        if i==jump:
                            key=g.refresh(f,key,z)
                            book=g
                        else:
                            next_key=book.advance(key,z)
                            if z==0:
                                self.assertEqual(next_key,key)
                            key=next_key
                        self.assertTrue(0<=key<book.width)
                    self.assertEqual(book.finish(key,row[-1]),direct(row,b)[::-1])

    def test_books_are_fixed_before_any_input(self):
        book=Sparse(64,16)
        self.assertIsInstance(book.books,tuple)
        self.assertEqual([q.t for q in book.books],list(range(64)))
        initial=dict(vars(book))
        for data in ((1,1,65535),(65535,1,1)):
            key=book.start()
            for x in data:
                key=book.advance(key,x)
            self.assertEqual(key,712)
            self.assertEqual(initial,vars(book))
            self.assertEqual(book.finish(key,0),direct(data+(0,)*61,16)[::-1])

    def test_dense_and_noop_thresholds(self):
        d=plan(64,16)
        self.assertEqual(d["unrefreshed"],4320575)
        self.assertEqual((d["bits"],d["sparse_bits"]),(22,23))
        self.assertEqual(d["feasible"],list(range(34,40)))
        self.assertEqual(min(d["one_reset"]),4102431)
        self.assertEqual(d["one_reset"].index(4102431)+1,36)
        self.assertEqual(d["greedy"],[0,39])
        self.assertEqual(images(64,16,35,64),4106368)
        self.assertEqual(images(64,16,63,28),4070742)
