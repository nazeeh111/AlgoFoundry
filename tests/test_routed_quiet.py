"""Test the deployed model on actual channel assignments and lower-bound worlds."""
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from algofoundry.routed_quiet import Covers, Rule, exhaustive, load
from verification.quiet_worlds import check_ratios, collision, finite, opposing
from verification.routed_quiet import logic, read, run


def forbidden(*args):
    raise AssertionError("unexpected oracle access")


class QuietTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load()

    def test_opposing_instruments(self):
        def test(n,row,book,hidden,correct):
            seen = set()
            def silent(s):
                self.assertNotIn(s,seen)
                self.assertEqual(s&1,0)
                self.assertGreater(s,0)
                seen.add(s)
                return s==hidden
            r = self.model.explain(n,row,0,book.__getitem__,silent)
            self.assertEqual(r.site,correct)
            self.assertEqual(r.questions,len(seen))
            self.assertLessEqual(r.order,n-sum(x!=0 for x in row)-2)
            seen.clear()
            for sparse in (True,False):
                q = exhaustive(n,row,0,book.__getitem__,silent,sparse=sparse)
                self.assertEqual(q.site,correct)
                seen.clear()
        self.assertEqual(finite(test),[1608,214,10])

    def test_split_silence(self):
        # The silence predicate need not be closed under union.
        # Every set partition on four events, against all 2^15 oracles.
        partitions = {0:{()}}
        for mask in range(1,16):
            partitions[mask] = set()
            for s in range(1,mask+1):
                if s&mask==s:
                    for rest in partitions[mask^s]:
                        partitions[mask].add(tuple(sorted((s,*rest))))
        allowed = [sum(1<<(s-1) for s in q) for q in partitions[15]]
        for labels in range(1<<15):
            cache = Covers(lambda s: bool(labels>>(s-1)&1))
            expected = any(labels&req==req for req in allowed)
            self.assertIs(cache.possible(15),expected)

    def test_same_rivals_reversed(self):
        # Exact signed sums. Added sites of zero do not change these answers.
        book = {}
        for signs in product((-1,1),repeat=4):
            for mask in range(16):
                x = sum(a*b for j,(a,b) in enumerate(zip((10,1,5,8),signs)) if mask>>j & 1)
                book.setdefault(x,set()).add(mask)
        self.assertEqual(book[0],{0})
        self.assertEqual(book[8],{8,15})
        for row,answer in [([1,5,0,0],0),([1,5,8,0],1),([0,5,8,1,0,0],1)]:
            got = self.model.explain(4,row,0,book.__getitem__,forbidden)
            self.assertEqual(got.site,answer)
            self.assertEqual(got.questions,0)

    def test_same_count_cycle(self):
        # Each edge has the same number of nonquiet channels.
        book = {"x":(2,11),"y":(4,7),"z":(8,13)}
        self.assertFalse(collision(book,[]))
        for a,b in [("x","y"),("y","z"),("z","x")]:
            self.assertEqual(self.model.select(4,[a,b,0,0],0,book.__getitem__,forbidden),0)
            self.assertEqual(self.model.select(4,[b,a,0,0],0,book.__getitem__,forbidden),1)
        # Adding AB and AC overlaps creates an actual ambiguity.
        self.assertTrue(collision({"x":[2,3],"y":[4,5]},[]))

    def test_skip_large_assignment_search(self):
        n = 163
        # A with the first nuisance. The remaining singletons have distinct causes.
        book = {i:(1<<i,) for i in range(2,n)}
        book[1] = (2,3)
        row = [*range(2,n),1,0]
        with patch("algofoundry.routed_quiet.combine",side_effect=forbidden):
            r = self.model.explain(n,row,0,book.__getitem__,forbidden)
        self.assertEqual((r.site,r.questions,r.joins),(n-2,0,0))
        self.assertEqual(self.model.select(4,[0,0,7,0],0,forbidden,forbidden),2)

    def test_hidden_groups_on_distinct_quiet_sites(self):
        choices = {"x":(2,11),"y":(4,5)}
        # Fitting x uses events 0, 1, 3. y alone uses event 2.
        # Extra events 4 and 5 each emit a separate zero.
        result = self.model.explain(6,["y","x",0,0,0,0],0,choices.__getitem__,{16,32}.__contains__)
        self.assertEqual(result.site,1)
        self.assertEqual(result.reason,"completion")
        self.assertEqual(result.order,2)

    def test_reject_broken_inputs_and_weights(self):
        with patch.object(Path,"read_bytes",return_value=b"{}"):
            with self.assertRaisesRegex(ValueError,"unexpected quiet"):
                load()
        for n,row in ((2,[1,1]),(True,[1,2,3]),(3,[0,0,0]),(3,[1,2,3,4])):
            with self.assertRaises(ValueError):
                self.model.select(n,row,0,forbidden,forbidden)
        for masks in ((True,),(),(0,),(-1,), (16,)):
            with self.assertRaises(ValueError):
                self.model.select(4,[1,2,0,0],0,lambda x:masks,forbidden)
        with self.assertRaisesRegex(ValueError,"bool"):
            Covers(lambda m:1).possible(16)
        with self.assertRaisesRegex(ValueError,"strict"):
            Rule((),1).select(3,[1,2,0],0,lambda x:[x],forbidden)

    def test_mutated_training(self):
        parameters,log = read()
        stage = log["stages"][1]
        d = {(k,tuple(x)) for k,x in stage["directions"]}
        edited = deepcopy(stage["runs"]["warm"])
        edited["attempts"][-1][3][0][0] = 3
        with self.assertRaisesRegex(ArithmeticError,"correction"):
            run(d,(1,0,0,0,0),edited)
        bad = deepcopy(parameters["terms"])
        bad[0][2] = 1
        with self.assertRaisesRegex(ArithmeticError,"theorem"):
            logic(bad)

    def test_controls_at_the_limit(self):
        self.assertEqual(check_ratios(96),4278)
        for n in range(3,6):
            book = {i:(1<<i,) for i in range(n)}
            row = list(range(n))
            self.assertEqual(self.model.select(n,row,None,book.__getitem__,forbidden),0)
            self.assertEqual(exhaustive(n,row,None,book.__getitem__,forbidden,sparse=True).site,0)

    def test_full_alphabet_and_quiet_identity(self):
        _,book,_,_ = next(opposing(6,3,1))
        self.assertIn(43,book["x"])
        self.assertIn(53,book["y"])
        sentinel = float("nan")
        self.assertEqual(self.model.select(2,[1,2,sentinel],sentinel,lambda x:[x],forbidden),0)
