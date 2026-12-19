import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is only needed for training")
class TestTraining(unittest.TestCase):
    def test_gradient(self):
        import numpy as np
        from algofoundry.train import init, loss_grad
        rng = np.random.default_rng(9)
        x = rng.random((5, 4, 32))
        y = rng.integers(0, 5, (5, 4)).astype(float)
        y[0, 3] = np.inf
        p = init(101)
        _, grad = loss_grad(p, x, y)
        for param, diff in zip(p, grad):
            idx = np.unravel_index(np.argmax(abs(diff)), param.shape)
            old = param[idx]
            param[idx] = old + 1e-6
            up = loss_grad(p, x, y)[0]
            param[idx] = old - 1e-6
            down = loss_grad(p, x, y)[0]
            param[idx] = old
            self.assertAlmostEqual(diff[idx], (up - down) / 2e-6, places=6)
