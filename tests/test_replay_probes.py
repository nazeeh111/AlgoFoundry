"""Probe the original fitter, including the cases in which reset is essential."""
from collections import deque
from functools import lru_cache
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json
import zlib

from algofoundry import replay_probes
from algofoundry.routed_replay import load
from bench.routed_train import fit, pool, trial


@lru_cache(None)
def observed(triple):
    return frozenset(pool([trial(triple)]))


def replay(before, task):
    support, w = before
    current = support | observed(task)
    model, _ = fit(31, sorted(current), [*w,0,0,0])
    return current, tuple(model["weights"][:5])


class Identify(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.machine = load()
        cls.policy = replay_probes.load()
        cls.proof = json.loads(Path("results/routed/probe-certificates.json").read_bytes())
        cls.report = json.loads(Path("results/routed/probes.json").read_bytes())
        log = json.loads(zlib.decompress(Path("results/routed/replay.zlib").read_bytes()))
        cls.alphabet = [tuple(g[0]) for g in log["groups"]]

    def test_actual_checkpoint_after_each_training_prefix(self):
        # Build a reachable checkpoint per compressed state with the uncompiled
        # trainer. Answer every probe by re-fitting on the true accumulated data.
        m = self.machine
        initial = {0: (frozenset(), (0,)*5)}
        pending = deque([0])
        worst = {}
        while pending:
            start = pending.popleft()
            saved = current = initial[start]
            self.assertEqual(saved[1],m.observe(start))
            for j,k in enumerate(m.transitions[start]):
                if k not in initial:
                    initial[k] = replay(saved, self.alphabet[j])
                    pending.append(k)

            def query(task, reset):
                nonlocal current
                current = replay(saved if reset else current, task)
                return current[1]

            with patch("builtins.open",side_effect=AssertionError), patch.object(Path,"open",side_effect=AssertionError):
                result = replay_probes.diagnose(self.policy,saved[1],query)
            self.assertEqual(result.state,start)
            worst[saved[1]] = max(worst.get(saved[1],0), len(result.queries))
        self.assertEqual(len(initial),117)
        self.assertEqual(len(worst),49)
        self.assertEqual([worst[m.observe(g[0])] for g in self.proof["groups"]], self.report["price"])
        self.assertEqual(max(worst.values()),4)

    def test_mapping_and_fixed_schedules(self):
        m = self.machine
        for j,v in replay_probes.MENU.items():
            self.assertEqual(m.column(v),j)
        for group, schedule in zip(self.proof["groups"],self.proof["open_loop"],strict=True):
            self.assertLessEqual(len(schedule),4)
            distinct = set()
            for i in group:
                current = i
                transcript = []
                for reset, j in schedule:
                    current = m.advance(i if reset else current,self.alphabet[j])
                    transcript.append(m.observe(current))
                distinct.add(tuple(transcript))
            self.assertEqual(len(group),len(distinct))

    def test_restoring_only_the_weights_is_insufficient(self):
        group = max(self.proof["groups"],key=len)
        self.assertEqual(len(group),10)
        self.assertEqual(len({self.machine.observe(i) for i in group}),1)
        for task in self.alphabet:
            after = [self.machine.advance(i, task) for i in group]
            self.assertTrue(after == group or len(set(after)) < len(group))

    def test_teaching_menu_leaves_indistinguishable_states(self):
        pending = deque(tuple(x) for x in self.proof["unresolved"])
        seen = set(pending)
        while pending:
            a,b = pending.popleft()
            m = self.machine
            self.assertEqual(m.observe(a),m.observe(b))
            for task in ((3,1,1),(2,1,4),(2,4,1)):
                v = m.advance(a,task), m.advance(b,task)
                if v[0] != v[1] and v not in seen:
                    pending.append(v)
                    seen.add(v)
        self.assertEqual(len(self.proof["unresolved"]),5)

    def test_invalid_diagnostic_responses(self):
        def invalid(*_):
            return (0,0,0,0,8)
        for w in ((-3,2,-1,0,-3), (7,7,7,7,7), (False,0,0,0,0)):
            with self.assertRaises(ValueError):
                replay_probes.diagnose(self.policy,w,invalid)
        with patch.object(Path, "read_bytes", return_value=b"{}"):
            with self.assertRaisesRegex(ValueError,"diagnostic"):
                replay_probes.load()
