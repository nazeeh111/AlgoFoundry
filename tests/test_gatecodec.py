"""Development and adversarial inputs only. Test generation is not invoked."""
from decimal import Decimal, localcontext
from pathlib import Path
from random import Random
from unittest import TestCase
import json

from algofoundry.gatecodec import (
    ZERO, atom, atoms, canonical, compile_image, fit, locations, possible, ramp,
    residuals, sections, shape, unpack,
)
from algofoundry.gatesearch import REGULAR, TileSearch, discover, refine
from algofoundry.gaterank import order
from bench.bittruth import Format, U, blank, exp_neg, normal_tail, rne
from bench.gate_protocol import custom, libraries, exclusions
from verification.gate_four import example
from verification.gate_reference import D, cdf, values, nearest, safe
from verification.gate_game import inspect


def fits_by_pairs(y, h, width):
    """Independent feasibility test by all strips instead of slope search."""
    if width < 0:
        return False
    a, b = -32768, 32767
    for j in range(64):
        for i in range(j):
            d = 64*(y[j]-y[i])+h[i]-h[j]
            k = j-i
            slack = (64 << width)-1
            a = max(a, (d-slack+k-1)//k)
            b = min(b, (d+slack)//k)
            if a > b:
                return False
    return True


class ProgramTests(TestCase):
    def test_integer_solver_and_reused_proofs(self):
        rng = Random(72)
        library = libraries()["components"]
        vectors = [example(), (12,)*64, tuple([0, 65535]*32)]
        vectors += [tuple(rng.randrange(65536) for _ in range(64)) for _ in range(5)]
        vectors += [tuple(300+i+round((i-g)**2/37) for i in range(64)) for g in range(0, 64, 7)]
        for y in vectors:
            pick, calls, work = refine(y, library)
            self.assertLessEqual(len(calls), 32)
            self.assertGreaterEqual(work, 9*32)
            for t in library:
                h = shape(t)
                p = fit(y, h)
                self.assertTrue(fits_by_pairs(y, h, p.width))
                self.assertFalse(fits_by_pairs(y, h, p.width-1))
                self.assertFalse(possible(y, h, p.pairs, p.width-1))
                self.assertLessEqual(min(16, pick[1].width), min(16, p.width))
                if p.width <= 16:
                    delta = residuals(y, h, p)
                    actual = [((p.phase+p.slope*i+h[i])//64+r) % 65536
                              for i, r in enumerate(delta)]
                    self.assertEqual(tuple(actual), y)
        self.assertEqual(fit(example(), shape(ZERO)).width, 2)

    def test_pair_set_sharpness(self):
        self.assertEqual(inspect([i for i in range(64) if i not in (3, 13, 39, 61)]),
                         (4, 64, 1, 5))

    def test_invalid_oracle(self):
        y = example()
        def forged(j):
            return fit(y, shape(ZERO)), {}
        with self.assertRaises(ArithmeticError):
            discover((ZERO,), {i: y[i] for i in REGULAR}, forged)

    def test_banks_and_repeats(self):
        for p in (7, 10):
            length = Format(p).infinity
            y = blank(p)
            for i in range(length):
                y[i] = (3*i+1)//5
                y[i+32768] = 32768+(i % 128)**2//64+(i//128)*55
            lib = (ZERO,)
            points = locations(sections(y, p))
            self.assertEqual(len(points), 2)
            image = compile_image(y, p, lib, {
                i: (0, fit(y[i:i+64], shape(ZERO))) for i in points})
            self.assertEqual(image.size(), 99)
            self.assertEqual(y, [image.evaluate(i, lib) for i in range(65536)])

    def test_literal_and_payload_boundaries(self):
        p = 10
        y = blank(p)
        half = Format(p).infinity
        rng = Random(188)
        for start in (0, 32768):
            y[start:start+half] = [rng.randrange(65536) for _ in range(half)]
        lib = (ZERO, (0, atom(0, 511)))
        points = locations(sections(y, p))
        image = compile_image(y, p, lib, {
            i: (1, fit(y[i:i+64], shape(lib[1]))) for i in points})
        self.assertEqual(y, [image.evaluate(i, lib) for i in range(65536)])

    def test_bases_and_controls(self):
        seeds = list(atoms())
        self.assertEqual(len(set(seeds)), 979)
        for a in seeds:
            self.assertEqual(atom(*unpack(a)), a)
        self.assertEqual(len(exclusions()), 5326)
        y = tuple((x+11)**2//31 for x in range(64))
        self.assertEqual(len(set(custom(y))), 32)
        lib = libraries()["components"]
        rank = json.loads(Path("model/gate-risk.json").read_bytes())["components"]
        self.assertEqual(sorted(order(y, lib, rank)), list(range(32)))
        self.assertEqual(canonical(y), canonical([v+27-2*i for i, v in enumerate(y)]))
        self.assertEqual(ramp(tuple((i+1)//3 for i in range(64))), (1, 3, 1))
        answers = []
        for mode in ("tree", "chord", "fixed", "sample"):
            answer, calls = TileSearch(lib, order=mode, weights=rank).search(y)
            self.assertEqual(sum(q[2]+1 for q in calls), len(lib))
            answers.append(answer[1].width)
        self.assertEqual(len(set(answers)), 1)


class ReferenceTests(TestCase):
    def test_word_conversion(self):
        for f in (7, 10):
            fmt = Format(f)
            grid = values(f)
            for i in range(fmt.infinity):
                self.assertEqual(grid[i]*U, fmt.decode(i)*D)
                self.assertEqual(i, fmt.encode(fmt.decode(i)))
        self.assertEqual([rne(k, 1) for k in (5, 7)], [2, 4])

    def test_midpoints(self):
        rng = Random(9)
        for f in (7, 10):
            grid, fmt = values(f), Format(f)
            for _ in range(4000):
                i = rng.randrange(fmt.infinity-1)
                y = grid[i]+(grid[i+1]-grid[i])*rng.randrange(1, 100000)//100003
                w = nearest(y, grid)
                a, b = safe(f, w, y-1, y+1, grid)
                for p, e in ((a, None), (b, 1-fmt.bias)):
                    self.assertEqual(fmt.intermediate(y*U//D, p, e), w)
                    if p > f+2:
                        self.assertNotEqual(fmt.intermediate(y*U//D, p-1, e), w)

    def test_component_enclosures(self):
        with localcontext() as c:
            c.prec = 236
            for n in (0, 3, 37, 347, 2134, 32121, 320000, 900000, 1048575):
                x = n*U//65536
                t = Decimal(n)/65536
                a, b = normal_tail(x)
                u, v = cdf(n*D//65536, t)
                self.assertTrue((U-b)*D <= v*U and (U-a)*D >= u*U)
                a, b = exp_neg(x)
                self.assertTrue(a <= (-t).exp()*U <= b)
