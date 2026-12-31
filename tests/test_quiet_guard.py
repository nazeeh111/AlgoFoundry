"""Guardrail replay including every special and final decision."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from unittest import TestCase

from algofoundry.quiet_balance import problem
from algofoundry.quiet_guard import load
from algofoundry.quiet_rank import PROGRAMS, as_rule
from bench.balance_eval import submit
from bench.guard_eval import catalog, deployments, unordered
from verification.quiet_game import DELTA, concrete, solutions
from verification.quiet_guard import move, next_states, ordered, universe


class TestGuard(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = deployments()
        cls.books = catalog()[0]
        cls.menu, cls.root, cls.masks = universe()

    def test_inventory_and_queries(self):
        self.assertEqual(self.menu, problem().menu)
        self.assertEqual({DELTA[r]: mask for r, mask in self.masks.items()},
                         dict(problem().support))
        with self.assertRaises(ValueError):
            load("learned")
        for bad in ((True,)*6, (0,)*5, (2,)*6, DELTA[280]+(0,), (1, 0, 0, 0, 0, 0)):
            with self.assertRaises(ValueError):
                load().search(lambda _: bad)

    def test_necessity_of_priority(self):
        result = unordered(self.models, self.books["game"][96])
        self.assertEqual(len(result["runs"]["guard_late"]), 6)
        self.assertTrue(ordered([(14512, 280), (11312, 255), (8444, 576)]))
        self.assertFalse(ordered([(11312, 292), (8444, 576)]))

    def test_no_repair_loses_three(self):
        ds = concrete(self.books["game"][65])
        order = [280, 255, 576, 256, 294, 318]
        self.assertTrue(set(order) <= ds)
        order += sorted(ds-set(order))
        m = load()
        costs = [len(submit(s, order)[1]) for s in (m.reference, m, replace(m, repairs={}))]
        self.assertEqual(costs, [4, 5, 7])

    def test_paid_failures_and_zero_regret_obstruction(self):
        for i, prefix, answer in ((1, [], 14512), (13, [280], 11312)):
            ds = concrete(self.books["game"][i])
            self.assertEqual(solutions(ds).bit_count(), 1)
            order = prefix + sorted(ds-set(prefix))
            for tag in ("uniform", "late"):
                policy = load(tag)
                simple = submit(policy.reference, order)[1]
                corrected = submit(policy, order)[1]
                self.assertEqual(len(simple), len(prefix)+1)
                self.assertEqual(len(corrected), 1+2*len(prefix))
                self.assertEqual(simple[-1], [answer, None])
                self.assertEqual(corrected[-1], simple[-1])

    def test_all_inserted_final_decisions(self):
        # Exercise the actual search method. Cache only computations of the
        # same integer minimizer during this exhaustive regression test.
        for name, loss in (("uniform", 0), ("late", 39)):
            original = load(name)
            m = replace(original,
                        reference=SimpleNamespace(choose=lru_cache(None)(original.reference.choose)),
                        learned=SimpleNamespace(choose=lru_cache(None)(original.learned.choose)))
            hits = [0, 0]

            def run(route, j, index):
                expected = tuple((PROGRAMS[k], DELTA[r]) for k, r in route)
                expected += ((PROGRAMS[j], None),)
                stream = iter(expected)

                def ask(w):
                    v, d = next(stream)
                    self.assertEqual(w, v)
                    return d

                decision = m.search(ask)
                self.assertEqual(decision.rule, as_rule(PROGRAMS[j]))
                self.assertEqual(decision.history, expected)
                hits[index] += 1

            def replay(shadow, r, route):
                actual = shadow & self.masks[r]
                if not actual:
                    return
                if len(route) == 6:
                    self.assertEqual(actual.bit_count(), 1)
                    run(route, self.menu[actual.bit_length()-1], 0)
                    return
                j = move(shadow, loss)
                if j == 8444:
                    replay(actual, r, route)
                    return
                for d, t in next_states(shadow, j):
                    replay(t, r, (*route, (j, d)))

            def alternate(s, route):
                k = m.repairs.get(s, move(s, loss))
                run(route, k, 1)
                for d, t in next_states(s, k):
                    alternate(t, (*route, (k, d)))

            for r, s in next_states(self.masks[280], 8444):
                start = ((14512, 280), (8444, r))
                if r == 576:
                    alternate(s, start)
                else:
                    replay(self.masks[280], r, start)
            self.assertEqual(hits, [8359, 542])

    def test_global_contradiction_at_opening_and_insertion(self):
        # A real solvable routing with two matching words on opposing sites.
        # Their zero difference has no supporting envelope.
        from verification.quiet_panel import witnesses
        from verification.quiet_worlds import collision
        groups = [[2, 3, 7], [4, 13], [16, 49]]
        self.assertFalse(collision(dict(enumerate(groups)), []))
        _, rows = witnesses(dict(key=("equal", 6, 0), groups=groups))
        self.assertTrue({DELTA[280], (0,)*6} <= rows.keys())
        self.assertNotIn((0,)*6, problem().support)
        for priority in ([364], [280, 364]):
            answer, attempts = submit(load(), priority, feasible=False)
            self.assertFalse(answer.solved)
            self.assertEqual([d for _, d in attempts], priority)

    def test_infeasibility_can_end_before_seven(self):
        # Two incompatible comparisons are sufficient to stop when the
        # second answer is outside the envelope set of the first.
        m = load()
        for d, s in next_states(self.root, 14512):
            j = 8444 if d == 280 else move(s, 0)
            for r, t in next_states(self.root, j):
                if s & t:
                    continue
                stream = iter((DELTA[d], DELTA[r]))
                verdict = m.search(lambda w: next(stream))
                self.assertFalse(verdict.solved)
                self.assertEqual(len(verdict.history), 2)
                return
        self.fail("missing contradictory replies")
