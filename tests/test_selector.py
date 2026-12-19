import json
from pathlib import Path
import unittest
import numpy as np

from algofoundry.selector import (WIDTHS, classify, load, messages, observed, prepare)
from algofoundry.train_selector import (SPACE, SEEDS, all_queries, quantities)
from algofoundry.compress import reconstruct


class SelectorTraining(unittest.TestCase):
    def test_gradient(self):
        rng = np.random.default_rng(122)
        x = rng.normal(0, .2, size=sum(WIDTHS))
        active = rng.uniform(size=len(SPACE)) < .05
        loss, derivative = quantities(x,active)
        self.assertGreater(loss,0)
        for i,delta in enumerate(np.eye(len(x))*1.e-6):
            approx = (quantities(x+delta,active)[0]-quantities(x-delta,active)[0])/2.e-6
            self.assertAlmostEqual(derivative[i],approx,places=7)

    def test_actual_lessons(self):
        root = Path("results/selector")
        labels = json.loads((root/"inputs.json").read_text())
        pilot = json.loads((root/"pilot.json").read_text())
        self.assertEqual(len(pilot["fits"]), 2)
        self.assertEqual(sum(WIDTHS),20)
        for row, predictions in zip(labels,pilot["outputs"]):
            graph = reconstruct(row["taps"])
            p = prepare(graph,row["proposals"])
            self.assertEqual(all_queries(p).tolist(),predictions)
            self.assertEqual(max(classify(p,load())),row["bit"])
            a,b = [classify(p,c) for c in pilot["fits"]]
            self.assertEqual(a,b)
        records = json.loads((root/"learn.json").read_text())
        self.assertEqual([r["versions"][-1]["seed"] for r in records], SEEDS)
        for record in records:
            self.assertIn(record["versions"][-1]["code"],pilot["fits"])
            self.assertEqual(record["versions"][-1]["steps"],288)
            self.assertTrue(record["history"][-1]["match"])
        self.assertEqual((root/"selected.json").read_bytes(),Path("model/selector.json").read_bytes())

    def test_guarded_inputs(self):
        with self.assertRaisesRegex(ValueError,"cyclic"):
            prepare([{1,2},{0,2},{0,1}],[1])
        with self.assertRaisesRegex(ValueError,"terminal cycle must be odd"):
            prepare([{1,3,4},{0,2},{1,3},{0,2},{0}],[1])
        with self.assertRaisesRegex(ValueError,"degree-two"):
            prepare([{1},{0}],[1])
