"""Deployment, invalid-model handling and evidence checks for signed reductions."""
import json
from math import comb
from pathlib import Path
import unittest

from algofoundry.cancellation import (Space, Synthesizer, coefficients, lesson, score,
                                     transition, validate)
from bench.cancellation_train import train, transport, words


class Cancel(unittest.TestCase):
    model = json.loads(Path("model/cancellation.json").read_text())

    def test_deployment(self):
        for n in (0, 1, 2, 3, 5, 8, 11, 27, 47, 64, 83):
            for p, q in ((1, 1), (4, 3), (3, 4), (7, 5), (13, 17), (99, 99)):
                w = coefficients(self.model, n, p, q)
                self.assertEqual(len(w), n+1)
                for j in range(n+1):
                    self.assertEqual(w[j]*p**n, w[0]*comb(n, j)*p**(n-j)*q**j)
                signal = [(-1)**i for i in range(n+1)]
                self.assertEqual(score(w, signal)*p**n, w[0]*(p-q)**n)

    def test_one_bit(self):
        for lab in (transport, words):
            self.assertTrue(lab([2, -1, 0], 1, 1))
            self.assertFalse(lab([2, -2, 0], 1, 1))
        student = Synthesizer()
        with self.assertRaises(ValueError):
            lesson(student, {"order": 0, "weights": [1, 1]}, (2, 0, 1, 1),
                   lambda z, p, q: 0)
        self.assertFalse(student.observations)

    def test_refit_and_history(self):
        sessions, final = train()
        self.assertEqual(final, self.model)
        self.assertEqual(sessions, json.loads(Path("results/cancellation/training.json").read_text()))
        g = sessions["growing"]
        earlier = g["programs"][g["checkpoints"][0]["program"]]
        self.assertNotEqual(score(coefficients(earlier, 2, 1, 1), [2, -1, 0]), 0)
        self.assertEqual(score(coefficients(final, 2, 1, 1), [2, -1, 0]), 0)
        self.assertEqual([r["dimensions"][2] for r in g["checkpoints"]], [14, 6, 1])

    def test_last_pivot(self):
        space = Space(3)
        self.assertTrue(space.add([0,0,2]))
        self.assertTrue(space.add([2,1,3]))
        self.assertFalse(space.add([4,2,1]))
        self.assertEqual(list(space.kernel()), [[1, -2, 0]])

    def test_reject_bad_coefficients(self):
        clean = self.model
        for rule in (dict(clean, order=False), dict(clean, extra=0),
                     dict(clean, weights=[0]*30),
                     dict(clean, weights=[False]+clean["weights"][1:]),
                     dict(clean, weights=[2*x for x in clean["weights"]]),
                     dict(clean, weights=clean["weights"][:-1])):
            with self.assertRaises(ValueError):
                validate(rule)
        for w in ([1, 0], [1, -1]):
            self.assertIsNone(coefficients(dict(order=0, weights=w), 5, 1, 2))
        with self.assertRaises(ValueError):
            score((1, 3), [1])
        with self.assertRaises(ValueError):
            score((1, 1), [2, -2.0])


if __name__ == "__main__":
    unittest.main()
