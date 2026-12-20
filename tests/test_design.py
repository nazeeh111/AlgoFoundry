"""User-facing synthesis, verifier and signed integer deployment tests."""
from fractions import Fraction as F
from itertools import product
from math import factorial
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from algofoundry.design import design,evaluate,header,commit_outputs,dynamic_range,describe
from algofoundry.signal import Spec


class DesignTest(unittest.TestCase):
    def test_published_illustrations(self):
        for filename,spec in (("derivative",Spec(8,15)),("forecast",Spec(5,10,(1,)))):
            result,stats=design(spec)
            expected=json.loads(Path(f"examples/precision/{filename}.json").read_bytes())
            self.assertEqual(result,expected)
            self.assertGreater(stats["work"]["decisions"],0)
            if filename=="derivative":
                self.assertEqual(header(result),Path("examples/precision/filter.h").read_text())
                self.assertEqual(describe(result)["fractional_bits"],13)
                self.assertEqual(evaluate(result,[i**8 for i in range(16)]),factorial(8))
            else:
                self.assertEqual(evaluate(result,[100+i*i-5*i for i in range(11)]),106)

    def test_odd_derivative_and_weighted_noise(self):
        spec=Spec(3,6,(),(2,1,3,1,5,1,1))
        cert,_=design(spec)
        row=describe(cert)["numerator"]
        base=[i**3-4*i**2+7 for i in range(7)]
        self.assertEqual(evaluate(cert,base),6)
        for direction in (-1,1):
            x=[a+direction*w*((b>0)-(b<0)) for a,w,b in zip(base,spec.weights,row)]
            self.assertEqual(evaluate(cert,x),6+direction*F(describe(cert)["noise_bound"]))
        with self.assertRaises(ValueError):
            evaluate(cert,[1,2])

    def test_integer_extrema(self):
        for coefficients in ((-3,7,5),(-1,-2,-4),(2,4,8)):
            exact=[sum(a*b for a,b in zip(coefficients,x))
                   for x in product(range(-4,4),repeat=3)]
            interval=dynamic_range(coefficients,3)
            self.assertEqual(interval["lowest"],min(exact))
            self.assertEqual(interval["highest"],max(exact))
            b=interval["signed_bits"]
            self.assertTrue(-(1<<(b-1))<=min(exact)<=max(exact)<1<<(b-1))
            self.assertFalse(-(1<<(b-2))<=min(exact)<=max(exact)<1<<(b-2))

    def test_no_partial_overwrite(self):
        with TemporaryDirectory() as dest:
            a=Path(dest)/"a"
            b=Path(dest)/"b"
            b.write_bytes(b"previous")
            with self.assertRaises(ValueError):
                commit_outputs([(a,b"new"),(b,b"different")])
            self.assertFalse(a.exists())
            self.assertEqual(b.read_bytes(),b"previous")
            with self.assertRaises(ValueError):
                commit_outputs([(a,b"1"),(a,b"2")])
            self.assertFalse(a.exists())


if __name__=="__main__":
    unittest.main()
