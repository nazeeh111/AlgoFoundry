import copy
import importlib.util
from pathlib import Path
import unittest

from algofoundry.matrix import Matrix, synthesize
from algofoundry.replay import ledger, history


class TestEvidence(unittest.TestCase):
    def test_history(self):
        t=Matrix.sets("small", [[1,2,3,4],[2,3,4,7],[1,2,5,6],[1,5,7],[1,4,5,7]])
        for method in ["uct","adapt","roll","greedy","beam","conflict"]:
            p,=synthesize([t],method,timeline=True,attempts=50,budget=3)
            history(t,p)
            self.assertEqual(len(ledger(t,p["trace"])["ops"]),len(p["ops"]))
            bad=copy.deepcopy(p)
            bad["history"][0][1][-2]+=1
            with self.assertRaises(ValueError):
                history(t,bad)

    def test_reverse_shifts(self):
        t=Matrix("shifts",2,2,tuple((r,c,3*i+r,2*i+c,i) for r in range(2)
                                    for c in range(2) for i in range(4)))
        for side in ["forward","reverse","both"]:
            p,=synthesize([t],"random",side=side,attempts=5,timeline=True)
            history(t,p)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "training environment required")
    def test_manifest_refuses_drift(self):
        from algofoundry.integrity import bind
        path=Path("build/test-evidence/manifest.json")
        bind(path,{"weights":"a","split":"test"})
        for mutated in [{"weights":"b","split":"test"},{"weights":"a","split":"other"}]:
            with self.assertRaises(ValueError):
                bind(path,mutated)
