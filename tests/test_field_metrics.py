from fractions import Fraction
from itertools import product
from unittest import TestCase

from bench.field_metrics import paired,tail
from bench.qwen_policy import decision,translate,vector


class FieldMetrics(TestCase):
    def test_signs(self):
        for values in ([],[0],[2,0,-1,-3,6],[3,3,3,-2,1,0],[-1,-1],[-4,4,0,1,3,3,2]):
            p=Fraction(sum(sum(v*s for v,s in zip(values,sign))>=sum(values)
                           for sign in product((-1,1),repeat=len(values))),1<<len(values))
            self.assertEqual(p,Fraction(tail(values)))

    def test_paired_instrument(self):
        entries=[(f"heat-0-5-{j}-{name}",dict(a=dict(loss=0),b=dict(loss=2)))
                 for j in range(2) for name in ("uniform","unequal","shift")]
        result=paired(entries,"a","b")
        self.assertEqual((result["blocks"],result["p"],result["saved"]),(2,"1/4",12))

    def test_margins(self):
        self.assertEqual(decision(((1,2),(5,4))),2)
        self.assertEqual(decision(((1,3),(2,4))),0)
        q=[0]*27
        self.assertEqual(translate("branch",q)[0],translate("branch",q)[1])
        q[9]=-1000000
        self.assertEqual(vector(q,"branch"),[2,50,50])
        self.assertEqual(vector(q,"repair"),[50,50,2])
