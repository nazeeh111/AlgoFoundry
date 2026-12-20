"""Regression tests for executable rank and measurement certificates."""
import unittest
from verification.law_results import run_algebra
from verification.law_weights import span_certificate
from verification.law_inputs import line


def spurious_detached():
    # In basis (e,D=c+x,x) where x*x=2D, the ordinary program still
    # represents F(T)=|V(T)|-6. D masquerades as the detached coordinate.
    return dict(rank=3,unit=[1,0,0],read=[-5,1,0],
                product=[[[1,0,0],[0,0,0],[0,0,0]],
                         [[0,1,0],[1,2,2],[0,2,2]],
                         [[0,0,1],[0,0,0],[1,0,0]]],
                gram=[[-5,1,0],[1,2,2],[0,2,2]],
                up=[[1,0,0],[1,1,0],[-1,"11/5","16/5"]],
                mark=[[0,-2,-2],[6,0,0],[-1,"11/5","16/5"]])


class CertificateTests(unittest.TestCase):
    def test_reject_detached(self):
        with self.assertRaisesRegex(ValueError,"detached"):
            run_algebra(spurious_detached())

    def test_dependent(self):
        span_certificate([[1,0,0],[0,1,0]],[[0,0,5]],3,2)
        with self.assertRaisesRegex(ValueError,"pivot"):
            span_certificate([[1,0,0],[2,0,0]],[[0,0,5]],3,2)
        with self.assertRaisesRegex(ValueError,"residual"):
            span_certificate([[1,0,1],[0,1,0]],[[0,0,5]],3,2)

    def test_input_scaling(self):
        self.assertEqual(line([3,-6,0,1,2,0]),line(["-3/2",3,0,"-1/2",-1,0]))
        self.assertNotEqual(line([3,-6,0,1,2,0]),line([3,-6,1,1,2,0]))
