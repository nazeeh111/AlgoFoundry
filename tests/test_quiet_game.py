"""Exercise the hidden-instrument solver and try to falsify both bounds."""
from copy import deepcopy
from fractions import Fraction
from itertools import permutations
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from algofoundry.quiet_game import load
from bench.quiet_deploy import hard_example, all_four, replies
from bench.quiet_orders import probability
from verification.quiet_game import concrete, read, upper, lower, DELTA, solutions, PRIVATE
from verification.quiet_orders import mass


class SevenTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof,cls.cases = read()
        cls.agents = [load(k) for k in ("trained","frequency","simple")]
        cls.books = cls.cases["books"]+cls.cases["extra"]

    def test_exactly_seven_for_real_instruments(self):
        for controller in self.agents:
            i,groups,ordering,out = hard_example(controller,self.cases)
            self.assertEqual(len(out.history),7)
            self.assertEqual(self.books[i],groups)
            self.assertEqual(set(ordering),concrete(groups))
            self.assertGreater(all_four(groups,out.rule)[0],0)

    def test_solve_all_separating_instruments_in_both_orders(self):
        for groups in self.books:
            ds = concrete(groups)
            for reverse in (True,False):
                order = sorted(ds,reverse=reverse)
                for agent in self.agents:
                    result = agent.search(lambda w:replies(w,order))
                    self.assertTrue(result.solved)
                    self.assertLessEqual(len(result.history),7)
                    self.assertTrue(solutions(ds)>>PRIVATE.index(result.history[-1][0])&1)
                    self.assertEqual(len({w for w,_ in result.history}),len(result.history))

    def test_portfolio_is_irredundant(self):
        menu = self.agents[0].menu
        for j,i in enumerate(self.cases["menu"]):
            ds = concrete(self.books[i])
            self.assertEqual([k for k,w in enumerate(menu) if replies(w,ds) is None],[j])

    def test_reject_corrupt_artifacts(self):
        d = Path("model/quiet-game.zlib").read_bytes()
        with patch.object(Path,"read_bytes",return_value=d+b"0"):
            with self.assertRaisesRegex(ValueError,"unexpected game"):
                load()
        bad = deepcopy(self.proof)
        bad["replies"][0][1] = "0"
        with self.assertRaisesRegex(ArithmeticError,"reply masks"):
            upper(bad)
        bad = deepcopy(self.proof)
        bad["policies"]["trained"][-1][1] = 1
        with self.assertRaisesRegex(ArithmeticError,"root"):
            upper(bad)
        bad = deepcopy(self.cases)
        bad["nodes"][-1][0][1] = bad["root"]
        with self.assertRaisesRegex(ArithmeticError,"counterexample"):
            lower(bad,self.agents[0].menu)
        bad = deepcopy(self.cases)
        bad["nodes"][-1] = bad["nodes"][-1][:1]
        with self.assertRaisesRegex(ArithmeticError,"uncovered"):
            lower(bad,self.agents[0].menu)

    def test_no_hidden_data_or_training_access(self):
        with patch.object(Path,"read_bytes",side_effect=AssertionError):
            # If a comparison is zero, no strict score can possibly pass it.
            for agent in self.agents:
                r = agent.search(lambda w:(0,)*6)
                self.assertFalse(r.solved)
                self.assertEqual(len(r.history),1)
            with self.assertRaisesRegex(ValueError,"invalid reply"):
                self.agents[0].search(lambda w:(1,0,0,0,0,0))
            for invalid in [(1,), (0,0,0,0,0,-2), (0,False,0,0,0,0)]:
                with self.assertRaisesRegex(ValueError,"invalid reply"):
                    self.agents[0].search(lambda w:invalid)

    def test_refutation_on_cycle(self):
        # No ordering of these three nonquiet symbols can be correct.
        hidden = concrete([[2,11],[4,7],[8,13]])
        self.assertIn(DELTA.index((0,)*6),hidden)
        for controller in self.agents:
            outcome = controller.search(lambda w:replies(w,sorted(hidden)))
            self.assertFalse(outcome.solved)
            self.assertLessEqual(len(outcome.history),7)

    def test_two_counts_of_order_probability(self):
        for tests in (((1,{1,3,4}),(2,{2,3,4,5})), ((2,{2,4}),(4,{2,4})),
                      ((1,{1,2}),(2,{2,3}),(4,{3,4})), ((1,{1,2}),(1,{1,4,5}))):
            events = [(j,frozenset(s)) for j,s in tests]
            constraints = {(j,k) for j,s in tests for k in s-{j}}
            good = sum(all(order.index(j)<order.index(k) for j,k in constraints)
                       for order in permutations(range(1,6)))
            self.assertEqual(probability(events),Fraction(good,120))
            self.assertEqual(mass(constraints),Fraction(good,120))
