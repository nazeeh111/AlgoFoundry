"""The transfer audit should detect tampering, including unverifiable cost changes."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import unittest

from verification import section as a
from verification import section_report as r


class SectionAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key="forecast-05-10-even"
        cls.record=a.read(Path("results/section-panel")/(cls.key+".json"))
        cls.spec=cls.record["spec"]

    def test_altered_actions_or_work(self):
        points=list(map(tuple,self.record["geometry"]["vertices"]))
        ref=self.record["methods"]["learn-768-101"]
        self.assertEqual(len(a.follow(self.spec,points,ref)),ref["work"]["decisions"])
        altered=deepcopy(ref)
        altered["trace"][0][5]+=1
        with self.assertRaises(ValueError):
            a.follow(self.spec,points,altered)
        altered=deepcopy(ref)
        altered["work"]["blends"]+=1
        with self.assertRaises(ValueError):
            a.follow(self.spec,points,altered)
        altered=deepcopy(ref["result"])
        altered["coordinates"][0]+=1
        with self.assertRaises(ValueError):
            a.check_signal(self.spec,altered,Fraction(self.record["geometry"]["norm"]),self.record["bits"])

    def test_external_call_record(self):
        row=a.read(Path("results/section-milp")/(self.key+".json"))
        r.validate_calls(row,self.record)
        row["answer"]["calls"][0]["nodes"]=2049
        with self.assertRaises(ValueError):
            r.validate_calls(row,self.record)
        row["answer"]["calls"].pop(0)
        with self.assertRaises(ValueError):
            r.validate_calls(row,self.record)

    def test_complete_first_comparison(self):
        left={"status":"success","expense":900}
        right={"status":"cap","expense":55}
        rows=[dict(methods=dict(x=left,y=right))]
        result=r.compare(rows,"x","y")
        self.assertTrue(result["better"])
        self.assertEqual(result["shared"],0)
        self.assertEqual(result["left"],0)
        self.assertEqual(result["right"],0)
        self.assertEqual(result["completion_delta"],1)
        self.assertFalse(r.compare(rows,"y","x")["better"])


if __name__=="__main__":
    unittest.main()
