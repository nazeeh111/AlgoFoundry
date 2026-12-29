"""Actual replay, projected classes, hidden-state witnesses and altered data."""
from copy import deepcopy
from functools import lru_cache
from itertools import product
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json

from algofoundry.routed import build, checked
from algofoundry.routed_replay import load, task_codes
from algofoundry.weighted_edge import book, replay_medium
from bench.routed_student import train
from bench.routed_train import fit, pack, pool, trial
from verification import routed_replay as proof
from verification.routed_stream import lines
from verification.weighted_edge import trajectory


@lru_cache(None)
def observations(v):
    return trial(v)


class ReplayTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = load()
        cls.advice = load("advice")
        cls.success = load("success")
        cls.report = json.loads(Path("results/routed/replay-witnesses.json").read_bytes())

    def compare(self, tasks):
        """Exercise the original trainer at each prefix, without its mask search."""
        examples = []
        w = [0]*8
        i = j = k = updates = 0
        for v in tasks:
            examples.append(observations(tuple(v)))
            direct, history = fit(31, pool(examples), w)
            self.assertIsNotNone(direct)
            updates += len(history)
            w = list(direct["weights"])
            i = self.full.advance(i, v)
            j = self.advice.advance(j, v)
            k = self.success.advance(k, v)
            self.assertEqual(pack(self.full.policy(i)), pack(direct))
            gap = w[2]+w[4]-w[0]
            self.assertEqual(self.advice.observe(j), (gap > 0) - (gap < 0))
            self.assertEqual(self.success.observe(k), int(gap > 0))
        return i, updates

    def test_ten_identical_models_need_ten_memories(self):
        seen = set()
        for history, target in self.report["histories"]:
            i, _ = self.compare(history)
            w, extra = self.full.split(i)
            self.assertEqual(list(w), self.report["fixed"])
            self.assertEqual(self.full.join(w, extra), i)
            seen.add(extra)
            for task, weight in zip(self.report["probes"], target, strict=True):
                successor, _ = self.compare(history+[task])
                self.assertEqual(self.full.advance(i,task), successor)
                self.assertEqual(list(self.full.observe(successor)), weight)
        self.assertEqual(seen, set(range(10)))

    def test_round_trip_and_reject_extraneous_bits(self):
        for i in range(117):
            w, extra = self.full.split(i)
            self.assertEqual(self.full.join(w,extra), i)
            self.assertTrue(0 <= extra <= 9)
            with self.assertRaises(ValueError):
                self.full.join(w,10)
        for bad in [-1, True, 117, 1.0]:
            with self.assertRaises(ValueError):
                self.full.advance(bad, (2,4,1))
        for bad in [(2,1,1), (0,2,3), (1.0,2,4), (True,2,4), ()]:
            with self.assertRaises(ValueError):
                self.full.advance(0, bad)
        with self.assertRaises(ValueError):
            self.advice.policy(0)
        with self.assertRaises(ValueError):
            self.full.join([0]*5, True)

    def test_longest_course_and_stationary_repetitions(self):
        course = self.report["maximum"]
        i, count = self.compare(course)
        self.assertEqual(count, 47)
        for v in course:
            self.assertEqual(self.full.advance(i, v), i)
        self.assertEqual(self.compare(course*2), (i,47))

    def test_arbitrary_scale_and_ambiguities(self):
        found = set()
        for v in lines():
            if "collision" in observations(v):
                with self.assertRaises(ValueError):
                    self.full.advance(0, v)
                continue
            huge = [q*10**120 for q in v]
            self.assertEqual(task_codes(huge), task_codes(v))
            found.add(self.full.column(v))
            self.compare([huge])
        self.assertEqual(found, set(range(25)))

    def test_downstream_fork_at_time_58(self):
        data, labels = trajectory(29, replay_medium(29), 1)
        row = tuple((6*a+24*b) % 29 for a,b in zip(data[56],data[58],strict=True))
        self.assertEqual((row, labels[58]), ((27,0,0), (1,0,0)))
        sets = book(29, (24,1,1))
        current = self.report["current"]
        first_weights = []
        for v, expected, scores in [((2,4,1), (20,1), [-5,-6,-6]), ((2,4,3), (), [-5,-4,-4])]:
            start, _ = self.compare([v])
            first_weights.append(self.full.observe(start))
            state, _ = self.compare([v,current])
            student = train(self.full.policy(state))
            self.assertEqual(student["hint"], expected)
            model = student["model"]
            lookup = build(model,sets.__getitem__)
            self.assertEqual([lookup.table[x] for x in row], scores)
            if expected:
                self.assertEqual(checked(model,sets).select(row), 0)
                self.assertEqual(pack(model), Path("model/routed.json").read_bytes())
            else:
                with self.assertRaisesRegex(ValueError, "failed comparison"):
                    checked(model,sets)
        self.assertEqual(first_weights[0], first_weights[1])

    def test_success_means_recovery_for_every_output(self):
        target = Path("model/routed.json").read_bytes()
        for w in set(self.full.outputs):
            i = self.full.outputs.index(w)
            model = train(self.full.policy(i))["model"]
            self.assertEqual(pack(model) == target, w[2]+w[4] > w[0])

    def test_advance_does_not_read_archives(self):
        with patch("builtins.open", side_effect=AssertionError), patch.object(Path, "open", side_effect=AssertionError):
            for i, triple in product(range(117), ((3,1,1), (2,4,1))):
                new = self.full.advance(i,triple)
                self.assertTrue(0 <= new < 117)

    def test_proof_rejects_tampering(self):
        models, log = proof.load_bytes()
        rays, actions, _ = proof.alphabet(models, log)
        changed = deepcopy(log)
        changed["fits"][0][2][0] = -1
        with self.assertRaisesRegex(ArithmeticError, "weight update"):
            proof.replay(changed, rays, actions)
        raw, rows, _ = proof.replay(log,rays,actions)
        altered = deepcopy(models)
        altered["machines"]["weights"]["transitions"][0][0] = 0
        with self.assertRaisesRegex(ArithmeticError, "simulation"):
            proof.machines(altered, log, raw, rows)
        with self.assertRaisesRegex(ArithmeticError, "equivalent"):
            proof.distinguish([0,0], [[0],[1]])
        with patch.object(Path, "read_bytes", return_value=b"{}"):
            with self.assertRaisesRegex(ValueError, "wrong replay"):
                load()
