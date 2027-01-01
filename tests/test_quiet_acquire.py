"""Falsification, cross-implementation checks and real independent verifier orders."""
from random import Random
from unittest import TestCase

from algofoundry.quiet_acquire import CODES, load, system, bits
from algofoundry.quiet_active import Experience, load as trained
from algofoundry.quiet_balance import IDS, problem
from algofoundry.quiet_field import load as prior
from algofoundry.quiet_rank import dot
from bench.acquire_fit import oracle
from verification.acquire import Audit, DIGEST, MODEL, lower, load as read
from verification.quiet_balance import IDX
from verification.quiet_game import DELTA, concrete, solutions
from verification.quiet_prior import ACTIONS


class AcquisitionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = load()
        cls.system = system()
        cls.audit = Audit(read(MODEL, DIGEST))
        cls.star = lower()

    def test_profile_classes(self):
        a = self.audit
        g = self.system
        self.assertEqual(g.reps, tuple(a.names))
        self.assertEqual(g.possible, tuple(a.allow))
        self.assertEqual(g.failures, tuple(a.fail))
        for v, cluster in zip(g.classes, a.clusters, strict=True):
            self.assertEqual([IDS[k] for k in bits(v)], cluster)
        self.assertEqual(g.expand(g.all_rows), (1 << 644)-1)
        for d, direction in enumerate(CODES):
            self.assertEqual(direction, DELTA[d])
            self.assertEqual(g.support[d], a.support.get(d, 0))
            if d in a.support:
                self.assertEqual(g.yes[d], a.full ^ a.wrong[d])

    def test_all_edits_and_extreme_replies(self):
        for (rows, cols, budget), action in self.policy.edits.items():
            self.assertEqual(action, self.audit.edits[rows, cols, budget])
            self.assertEqual(self.audit.clean(rows, cols), (rows, cols))
            self.assertEqual(self.system.normalize(rows, cols), (rows, cols, 0))
            self.assertIn(action, list(bits(rows)))
            maximal = self.system.negative(rows, cols, action)
            for d in bits(self.system.failures[action] & cols):
                child = self.system.support[d] & rows
                self.assertTrue(not child or any(child & t == child for t in maximal))

    def test_unsupported_rejection(self):
        answer = self.policy.recover(lambda _: (0,)*6)
        self.assertEqual(len(answer.history), 1)
        self.assertFalse(answer.positives)
        for bad in ((), (0,)*7, (True,)*6, (2,)*6, (1,)*5):
            with self.assertRaises(ValueError):
                self.policy.recover(lambda w: bad)

    def test_star_with_alternative_truthful_failures(self):
        center = self.star["base"]
        group = [center, *[center[:i]+center[i+1:] for i in range(6)],
                 *[center+[v] for v in self.star["add"]]]
        sets = []
        for i, book in enumerate(group):
            ds = sorted(concrete(book))
            labels = solutions(ds)
            expected = tuple(j for j in IDS if labels >> IDX[j] & 1)
            sets.append(expected)
            for mode in range(3):
                rng = Random(159+i)
                order = ds[::-1] if mode == 1 else ds

                def verify(w):
                    available = [d for d in order if dot(w, DELTA[d]) <= 0]
                    if not available:
                        return None
                    j = rng.choice(available) if mode == 2 else available[0]
                    return DELTA[j]

                answer = self.policy.recover(verify)
                self.assertEqual(answer.identifiers(), expected)
                self.assertLessEqual(len(answer.history), 16)
                if i == 0:
                    self.assertGreaterEqual(len(answer.history), 9)
        self.assertEqual(len(set(sets)), 10)

    def test_every_fitted_discovery_branch(self):
        # The training collector may continue after a success. The deployed
        # discovery policy terminates on success and has a different budget.
        fitted = trained().policy()
        root = problem().initial
        self.assertEqual(fitted.planner.shortest(root)[0], 7)
        paths = {root: []}
        todo = [root]
        edges = 0
        for state in todo:
            depth, ok = fitted.planner.shortest(state)
            index = next(i for i in fitted.order if ok >> i & 1)
            route = paths[state]
            stream = iter([*route, None])
            outcome = fitted.search(lambda _: next(stream))
            self.assertTrue(outcome.solved)
            self.assertEqual(len(outcome.history), len(route)+1)
            self.assertEqual(outcome.history[-1][0], ACTIONS[IDS[index]])
            self.assertLessEqual(len(route)+depth, 7)
            for mask, passed, d in problem().replies:
                if passed >> index & 1:
                    continue
                child = state & mask
                if child:
                    edges += 1
                    self.assertLess(fitted.planner.shortest(child)[0], depth)
                    if child not in paths:
                        paths[child] = [*route, d]
                        todo.append(child)
        self.assertGreater(edges, len(todo))
        print("Discovery table", len(todo), "states", edges, "supported rejection edges")

    def test_updates_and_prediction(self):
        model = trained()
        baseline = prior()
        expectation = tuple(sum(group[i] for group in (baseline.counts[1], baseline.counts[2],
                                                        baseline.counts[4])) for i in range(len(IDS)))
        self.assertEqual(model.tasks, 35)
        self.assertEqual(model.counts, expectation)
        ds = sorted(concrete(self.star["base"]))
        query, paid = oracle(ds)
        answer = self.policy.recover(query)
        old = Experience()
        updated = old.update(answer)
        self.assertEqual(old.tasks, 0)
        self.assertEqual(sum(updated.counts), len(self.star["accepted"]))
        self.assertTrue(any(d is None for _, d in paid[:-1]))
        verify, calls = oracle(ds)
        decoded = model.policy().search(verify)
        self.assertTrue(decoded.solved)
        self.assertLessEqual(len(calls), 7)
        self.assertIn(calls[-1][0], self.star["accepted"])

    def test_labeling_distinguishes_multiple_good_scores(self):
        query, calls = oracle([d for d in sorted(concrete([]))])
        result = self.policy.recover(query)
        self.assertEqual(result.identifiers(), IDS)
        self.assertLessEqual(len(calls), 16)
        self.assertTrue(all(d is None for _, d in calls))
