"""Independent attempts to refute the hindsight certificates."""
from fractions import Fraction
from functools import lru_cache
import json
from unittest import TestCase

from verification import seven as v
from verification import seven_tables as tables


class SevenTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = v.cohort()
        cls.report = json.loads(v.OUTPUT.read_bytes())
        cls.hits = {w: frozenset(i for i, rows in cls.tasks.items()
                                 if all(v.positive(v.ACTIONS[w], v.DELTA[d]) for d in rows))
                    for w in v.BIT}

    def test_all_fixed_costs_by_dynamic_programming(self):
        @lru_cache(None)
        def opt(left, budget):
            if not left or not budget:
                return len(left)
            return len(left) + min(opt(left - h, budget - 1) for h in distinct if left & h)
        # Even promising a free solution in position four gives the same bound.
        distinct = set(self.hits.values())
        self.assertEqual(opt(frozenset(self.tasks), 3), 57)
        self.assertEqual(sum(next(k for k, j in enumerate(v.FIXED, 1) if i in self.hits[j])
                             for i in self.tasks), 57)

    def test_all_possible_second_actions(self):
        # Alternate proof of width by finding every first actionable entry
        # of a ranking. A used entry must solve all the groups it reaches.
        g = self.report["classes"]
        required = {int(d): set(row["cases"]) for d, row in g.items()}

        @lru_cache(None)
        def width(left, ranked):
            if not left:
                return 0
            steps = set()
            for j, hits in self.hits.items():
                solves = {d for d in left if required[d] <= hits}
                passed = {d for d in left if v.positive(v.ACTIONS[j], v.DELTA[d])}
                if solves and (not ranked or solves == passed):
                    steps.add(left - solves)
            return 1 + min((width(s, ranked) for s in steps), default=100)
        self.assertEqual(width(frozenset(required), False), 4)
        self.assertEqual(width(frozenset(required), True), 5)
        self.assertEqual(len(set(v.FILTER[1:])), 5)

    def test_new_order_and_incompatible_first(self):
        ds = self.tasks[65]
        self.assertIn(316, ds & self.tasks[77])
        self.assertFalse(any({65, 77} <= hits for hits in self.hits.values()))
        self.assertNotIn(65, self.hits[8444])
        self.assertNotIn(77, self.hits[8444])
        self.assertIn(65, self.hits[8432])
        self.assertEqual({d for d in ds if not v.positive(v.ACTIONS[v.LOCKED[316]], v.DELTA[d])},
                         {292})
        with self.assertRaisesRegex(ArithmeticError, "first reply classes"):
            v.compression({i: t for i, t in self.tasks.items() if i != 111})

    def test_mutated_observation_and_bounds(self):
        data = v.load(v.DATA, v.EXPECTED)
        bounds = self.report["two_trial_floors"].copy()
        winner = v.variation(data, bounds)["winner"]
        self.assertEqual(sum(map(Fraction, winner.values())), 1)
        self.assertEqual(winner["frequency"], "125/168")
        with self.assertRaisesRegex(ArithmeticError, "another contender"):
            v.variation(data, dict(bounds, informed=64))
        data["primary"][0]["memory"][0][1] += 1
        with self.assertRaisesRegex(ArithmeticError, "path probabilities"):
            v.variation(data, bounds)

    def test_budget_zero_and_disjoint_envelopes(self):
        root, masks, f = v.safe_moves(v.read()[0])
        self.assertEqual(f(0, 0), v.UNIVERSE)
        self.assertEqual(f(root, 0), 0)
        self.assertEqual(f(root, 1), 0)
        state = masks[316] & masks[292]
        self.assertEqual(state.bit_count(), 13)
        choices = f(state, 5) & v.solutions(self.tasks[65])
        self.assertEqual(choices, v.BIT[8432])
        self.assertFalse(choices & v.BIT[11317])
        f.cache_clear()

    def test_publication_table_edits(self):
        source = tables.PAPER.read_text()
        actual = tables.extract(source)
        self.assertEqual(len(actual), 11)
        self.assertEqual(sum(len(rows) for rows in actual.values()), 66)
        tables.verify_tables(source, actual)
        row = "Four &27&42&64&64&5.17&2,022,132"
        self.assertEqual(source.count(row), 1)
        with self.assertRaisesRegex(ArithmeticError, "printed data differ in trial"):
            tables.verify_tables(source.replace(row, row.replace("&64", "&60")), actual)
        with self.assertRaisesRegex(ArithmeticError, "duplicate table"):
            tables.extract(source + source)

    def test_sparse_default_must_include_the_mark(self):
        from algofoundry.routed_quiet import combine, exhaustive, load
        # A is bit 0. B and C fit both visible readings but omit A.
        # B with AC leaves DE. ABE with C leaves D.
        labels = {"x": (2, 19), "y": (4, 5)}
        visible, _ = combine({0: labels["x"], 1: labels["y"]})
        self.assertIsNone(visible[2 | 4])
        self.assertEqual(visible[2 | 5], 1)
        args = (5, ("x", "y", None, None, None), None, labels.__getitem__)
        for silent, site in ((24, 1), (8, 0)):
            def quiet(mask):
                self.assertLessEqual(mask.bit_count(), 1)
                return mask == silent
            a = exhaustive(*args, quiet, sparse=True)
            b = load().explain(*args, quiet)
            self.assertEqual((a.site, b.site), (site, site))
