import json
from pathlib import Path
import unittest

from verification.basis import check, classify, comparisons, conflict, optimum


class BasisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=json.loads(Path("results/basis/cases.json").read_text())

    def test_standalone(self):
        self.assertEqual(check(self.cases)["cases"],191)

    def test_sharpness(self):
        guards={a for a,_ in comparisons()}
        def score(x):
            if x=="23*":
                return 1
            if x=="4444":
                return 2
            return 3 if x in guards else 0
        failures=[]
        for row in self.cases:
            tiles,graph=conflict(row["rows"])
            values=list(map(score,classify(graph)))
            root=tiles.index({(0,0),(0,1),(1,0),(1,1)})
            if values[root]==max(values):
                direct=sum(len(x)-1 for x in row["rows"])
                best,forced=optimum(graph,root)
                failures.append((len(graph),values.count(max(values)),direct,direct-best,direct-forced))
        self.assertEqual(failures,[(27,1,48,38,39)])
