import itertools
import random
import unittest

from algofoundry.grid import Grid, exact, verify_cover, matching_cover, neighbors
from algofoundry.proof import optimum


class TestGrid(unittest.TestCase):
    def test_rectangles(self):
        for w,h in [(1,10),(2,2),(5,8),(10,9),(19,21),(73,67)]:
            g = Grid.from_pixels(itertools.product(range(w), range(h)))
            result, cert = exact(g)
            self.assertEqual(len(cert["selected"]), ((w-1)*(h-1)+1)//2)
            self.assertEqual(len(result["out"]), w*h//2)

    def test_all_small_perforations(self):
        full = sorted(Grid.from_pixels(itertools.product(range(3),range(2))).bonds)
        for bits in range(1, 1 << len(full)):
            g = Grid(frozenset(e for i,e in enumerate(full) if bits>>i & 1))
            p,c = exact(g,seed=bits)
            self.assertEqual(len(p["ops"]),optimum(g.matrix("oracle")))
            self.assertEqual(set(c["selected"]),verify_cover(g.faces,c["matching"],c["cover"]))

    def test_certificates(self):
        rng = random.Random(95)
        for _ in range(75):
            faces = {(x,y) for x,y in itertools.product(range(13),range(17)) if rng.random() < .77}
            matching,cover = matching_cover(faces)
            verify_cover(faces,matching,cover)
            with self.assertRaises(ValueError):
                verify_cover(faces,matching[:-1],cover)
            with self.assertRaises(ValueError):
                verify_cover(faces,matching,cover[1:])
