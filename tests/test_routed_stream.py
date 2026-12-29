"""Exercise actual updates and attempt to break the independent certificates."""
from copy import deepcopy
import json
from itertools import permutations
from unittest import TestCase

from bench.routed_stream import REPRESENTATIVES, empty, retain, step
from bench.routed_student import train
from verification.routed import errors
from verification.routed_stream import boundary, closure, comparisons, load, verify_search


class Transfer(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = load()

    def test_mistake_guard_on_large_and_repeated_values(self):
        model = empty()
        for j, (t,u,v) in enumerate(REPRESENTATIVES):
            k = 10**40 + j + 1
            sample = [t*k, u*k, v*k]
            model = retain(model, iter(sample))
            self.assertEqual(model, self.log["states"][[1,2,2,3,4][j]])
            self.assertIs(retain(model, sample), model)
        self.assertIs(retain(model, (15485863,110,110)), model)
        self.assertEqual(train(model)["model"], self.log["students"][4]["model"])

    def test_discriminating_triple_in_any_position(self):
        # All orders of one easy task, one typical task and one decisive collision.
        for course in permutations(((1,2,2), (11,7,7), (9,3,3))):
            model = empty()
            for step in course:
                model = retain(model, step)
            self.assertEqual(model, self.log["states"][4])

    def test_magnitude_two_does_not_force_advice(self):
        w = [-1,1,-2]+[0]*5
        for task in ((1,2,2), (1,3,3), (2,3,3), (3,2,2)):
            self.assertEqual(errors(w, comparisons(task)), [])
        self.assertEqual(errors(w, comparisons((3,1,1))), [[148,65]])
        self.assertLess(w[2]+w[4], w[0])

    def test_unseen_unequal_inputs_require_different_replay(self):
        a = retain(empty(), (1,2,2))
        b = retain(empty(), (1,2,4))
        self.assertEqual(a, b)
        c = retain(a, (3,1,1))
        self.assertEqual(errors(c["weights"], comparisons((1,2,2))), [])
        self.assertEqual(errors(c["weights"], comparisons((1,2,4))), [[168,16]])
        self.assertEqual([e[3][0]["mask"] for e in self.log["ambiguity"]], [7,35])

    def test_changed_transition_is_rejected(self):
        bad = deepcopy(self.log)
        bad["guarded"][0][0][0] = 0
        with self.assertRaisesRegex(ArithmeticError, "retention"):
            closure(bad)

    def test_all_tasks_have_unequal_nuisances(self):
        # Both histories and their shared continuation lie outside U=V.
        next_pairs = comparisons((4,1,2))
        start = retain(empty(), (2,1,4))
        self.assertEqual(start, retain(empty(), (2,3,4)))
        self.assertEqual(start["mask"], 160)
        self.assertEqual(start["weights"], [0,0,0,0,0,2,0,1])
        guarded = retain(start, (4,1,2))
        self.assertEqual(guarded["mask"], 15)
        for v, expected, failures in (((2,1,4), 85, [[32,140],[140,16]]), ((2,3,4), 15, [])):
            previous = comparisons(v)
            for initial, pairs, answer in ((empty(), previous, start),
                                           (start, next_pairs, guarded),
                                           (start, next_pairs | previous, None)):
                model, trace = step(initial, pairs)
                verify_search(pairs, initial, model, json.loads(json.dumps(trace)))
                if answer is not None:
                    self.assertEqual(model, answer)
                else:
                    self.assertEqual(model["mask"], expected)
                    self.assertFalse(errors(model["weights"], pairs))
            self.assertEqual(errors(guarded["weights"], previous), failures)

    def test_changed_cap_is_rejected(self):
        bad = deepcopy(self.log)
        failure = next(row for row in bad["short"][0][2] if row[0] == 170)
        failure[2].pop()
        with self.assertRaisesRegex(ArithmeticError, "rejection"):
            boundary(bad)

    def test_reject_invalid_and_ambiguous(self):
        for v in ((2,1,1), (3,1,2), (0,1,1), (True,2,2), (1,3)):
            with self.assertRaises(ValueError):
                retain(empty(), v)
