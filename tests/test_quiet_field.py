"""Protocol validation on the separate four-event engineering fixtures."""
from copy import deepcopy
from itertools import combinations
from unittest import TestCase

from algofoundry.quiet_field import load, Policy
from algofoundry.quiet_rank import dot
from bench.field_exposed import FIXTURE
from bench.field_fit import train
from bench.field_run import aggregate, check_row, endpoints, episode, resources, NAMES
from bench.field_sensors import FAMILIES, generate, decodable, roster
from bench.quiet_targets import directions
from verification.field import Auditor, audit_endpoints, verify_counts
from verification.quiet_game import UNIVERSE, accepts, solutions
from verification.quiet_orders import primaries
from verification.field_sensor import alphabet
from verification.quiet_worlds import collision
from verification.routed_quiet import pack


class MeasurementTests(TestCase):
    @classmethod
    def setUpClass(cls):
        state, sizes, _ = resources()
        cls.state = state
        cls.tables = sizes["reachable"]
        cls.rows = [episode(FIXTURE, (f, 4, 0), i, state) for i, f in enumerate(FAMILIES)]
        cls.audit = Auditor(dict(seed=FIXTURE, methods=NAMES, cap=8, sizes=sizes))

    def test_all_proposals_and_reversed_replies(self):
        self.assertEqual([row["solutions"] for row in self.rows], [61, 644, 0, 2])
        for row in self.rows:
            self.audit.row(row["key"], row)
        report = aggregate(self.rows)
        self.assertEqual(report["sizes"]["primary"], 0)
        self.assertFalse(report["passed"])
        verify_counts(self.rows, report)

    def test_full_decision_tables_are_distinct(self):
        fingerprints = {digest for n, digest in self.tables.values() if n}
        self.assertEqual(len(fingerprints), 9)
        print("Reachable tables", self.tables)

    def test_stop_before_spurious_payment(self):
        book = self.rows[2]
        status, path = book["rounds"][0]["runs"][NAMES.index("plain")]
        self.assertEqual(status, "refuted")
        self.assertLess(len(path), 7)
        # Repeating the last paid failure is still a truthful reply.
        with self.assertRaisesRegex(ArithmeticError, "after refutation"):
            self.audit.solver.check_run("plain", path+[path[-1]], status)

    def test_synthetic_scoring_interventions(self):
        # Synthetic scoring rows use only old constraints, and intentionally
        # artificial prices. They do not represent discovery transcripts.
        # Strip the mandatory comparisons from one historical exposure.
        fixed = set(self.rows[1]["ordered"])
        exposure = {"controlled": [[]]}
        seen = {UNIVERSE}
        samples = []
        for _, record, chosen in primaries():
            ds = set(record["feedback"])
            hit = solutions(ds)
            if chosen and hit not in seen:
                samples.append(ds)
                seen.add(hit)
            if len(samples) == 4:
                break
        self.assertEqual(len(samples), 4)
        weakest = next(r for r in range(729) if accepts(r) == UNIVERSE
                       and all(r not in ds for ds in samples))
        sets = [fixed, *samples, samples[0], samples[0] | {weakest}, set(self.rows[2]["ordered"])]
        prices = dict(field=1, pair=2, signed=3, plain=4)
        rows = []
        for i, ds in enumerate(sets):
            hit = solutions(ds)
            calls = [["solved", [0]*prices.get(k, 5)] if hit else ["refuted", [0]] for k in NAMES]
            rounds = [dict(runs=deepcopy(calls), ns=[0]*len(NAMES)) for _ in range(2)]
            rows.append(dict(key=(FAMILIES[(i-1) % 4], 4, i), ordered=sorted(ds),
                             enabled=[True]*3, solutions=hit.bit_count(), rounds=rounds))
        tally = endpoints(rows, exposure)
        audit_endpoints(rows, tally, exposure)
        self.assertTrue(tally["passed"])
        self.assertEqual(tally["primary"], [1, 2, 3, 4, 6])
        self.assertEqual(tally["strict"], [1, 2, 3, 4])
        for row in rows:
            if row["solutions"]:
                row["rounds"][1]["runs"][NAMES.index("pooled")] = ["solved", [0]]
        tie = endpoints(rows, exposure)
        audit_endpoints(rows, tie, exposure)
        self.assertTrue(all(tie["checks"][0].values()))
        self.assertEqual([k for k, v in tie["checks"][1].items() if not v], ["leader"])
        self.assertFalse(tie["passed"])

    def test_fixture_separation(self):
        self.assertEqual(len(set(roster())), 288)
        self.assertTrue(all(n >= 6 for _, n, _ in roster()))
        self.assertEqual(len(set(NAMES)), 34)
        for f in FAMILIES:
            key = (f, 4, 0)
            self.assertEqual(pack(alphabet(FIXTURE, key)), pack(generate(FIXTURE, key)))

    def test_discover_from_card(self):
        requirements = directions(generate(FIXTURE, ("pulse", 4, 0)))
        policy = Policy(load().rank(), self.state[1]["field"].planner)
        answer = policy.search(lambda w: next((d for d in requirements if dot(w, d) <= 0), None))
        self.assertTrue(answer.solved)
        self.assertTrue(all(dot(answer.history[-1][0], d) > 0 for d in requirements))

    def test_corrupt_priority_and_missing_payment(self):
        original = self.rows[0]
        wrong = deepcopy(original)
        wrong["ordered"].reverse()
        with self.assertRaises(ArithmeticError):
            self.audit.row(original["key"], wrong)
        wrong = deepcopy(original)
        wrong["rounds"][0]["runs"][NAMES.index("field")][1].pop()
        with self.assertRaises(ValueError):
            check_row(wrong, deepcopy(original))
        with self.assertRaises(ArithmeticError):
            self.audit.row(original["key"], wrong)

    def test_third_site_can_reverse_the_answer(self):
        # Every pair shares an event. The first two sites disagree on
        # the allocation of event 8. The third one can conceal that swap.
        letters = [(2, 3), (4, 13), (16, 24)]
        self.assertTrue(decodable(letters[:2]))
        self.assertFalse(decodable(letters))
        for length in range(4):
            for group in combinations(letters, length):
                self.assertNotEqual(decodable(group), collision(dict(enumerate(group)), []))

    def test_update_history(self):
        model, story = train()
        self.assertEqual(load(), model)
        self.assertEqual([len(stage) for stage in story], [254, 5, 11, 7, 19])
        self.assertEqual(sum(hexmask == "0" for block in story for _, hexmask in block), 6)
        self.assertNotEqual(model.rank("permuted"), model.rank())
