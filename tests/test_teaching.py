from copy import deepcopy
from pathlib import Path
import json
import unittest

import numpy as np

from verification.teaching import losses, population, replay_heads, fourth_example, universal


class TeachingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=Path("results/compression")
        cls.fit=json.loads((folder/"joint.json").read_text())
        rows=json.loads((folder/"source.json").read_text())
        cls.data=[(r["features"],r["savings"]) for r in rows]

    def test_modified(self):
        pop=population(2)
        err=losses(pop,self.data)
        replay_heads(err,pop,self.fit,17)
        for key in ("early","late","history"):
            record=deepcopy(self.fit)
            if key=="history":
                record["exact"][key].pop()
            else:
                record["exact"][key]["w"][0]+=1
            with self.assertRaises(ValueError):
                replay_heads(err,pop,record,17)

    def test_separation(self):
        small=[self.data[i] for i in (0,4,191)]
        for k in (1,2,3,4,5):
            pop=population(k)
            inferred=~losses(pop,small+[fourth_example()]).any(axis=0)
            self.assertTrue(np.array_equal(inferred,universal(pop)))
