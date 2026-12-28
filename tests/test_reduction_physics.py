"""Directly count signed row lengths on small arrays from the design notes."""
from pathlib import Path
import json
from unittest import TestCase

from algofoundry.calibrated_layouts import CHANNELS, Instrument, pooled, priority
from algofoundry.probe_layouts import Grid
from algofoundry.cancellation_net import deploy


def realize(field, D):
    # Assign row slots by repeated divisibility tests rather than the
    # constructor's stepwise search within each channel.
    d = field.d
    correction = [(1 if i%2 else -1)-sum(col) for i,col in enumerate(zip(*field.tapes))]
    reserved = []
    for width, t in zip((*CHANNELS, 1), (*field.tapes, correction)):
        choices = [b for b in range(1, field.R+1, 2) if b%width == 0
                   and not any(b%v == 0 for v in CHANNELS if v != width)]
        p = max(0,*t)
        reserved.append((choices[:p],choices[p:p-min(0,*t)],t))
    physical = []
    for X in range(1 << d):
        rows = [field.L+int(X==0)] + [
            4*(field.R + 1 - b + d-X.bit_count()) for b in range(1, field.R+1)]
        for plus, minus, t in reserved:
            for b in plus:
                rows[b] += 1
            if X & D == D:
                e = t[X.bit_count()-field.m]
                for b in (plus if e>0 else minus)[:abs(e)]:
                    rows[b] += 1 if e>0 else -1
        physical.append(rows)
    return physical


def direct_price(field, physical, A, v):
    tail = len(range((field.R//v+1)*v, field.V, v))
    return sum(sum(lengths[::v])+tail for X,lengths in enumerate(physical) if not X&A)


class Pricing(TestCase):
    def test_both_physical_geometries(self):
        rule = json.loads(Path("model/cancellation.json").read_bytes())
        from bench.reduction_panel import layout, bank
        rank = bank()
        count = 0
        for d,m,tapes in (
                (4,2,[[0,1,0],[1,-1,1]]+[[0,0,0]]*4),
                (5,2,[[1,-1,1,-1],[0,1,0,-2],[1,0,0,1],[-1,2,0,1],[0]*4,[0]*4])):
            f = Instrument.make(d,m,tapes)
            g = Grid(d,m)
            arrays = {D: realize(f,D) for D in g.choices()}
            for D,s in arrays.items():
                for X, heights in enumerate(s):
                    self.assertTrue(heights[-1]>0 and all(x>=y for x,y in zip(heights,heights[1:])))
                    for i in range(d):
                        if X & (1<<i):
                            self.assertTrue(all(a>=b for a,b in zip(s[X^(1<<i)], heights)))
                fits = []
                for A in range(1 << d):
                    j = A.bit_count()
                    for v in (1, *CHANNELS):
                        h = direct_price(f, s, A, v)
                        prices = [h0 for bits,w in arrays.items() if A & bits
                                  for h0 in [direct_price(f, w, A, v)]]
                        self.assertTrue(all(x == f.baseline(j,v) for x in prices))
                        if v==1 and h << j <= f.capacity:
                            fits.append((h,A))
                        if v == 1:
                            self.assertEqual(h, f.baseline(j,v)-int(A==(g.mask^D)))
                        else:
                            z = tapes[CHANNELS.index(v)]
                            self.assertEqual(h-f.baseline(j,v), sum(
                                z[X.bit_count()-m] for X in range(1<<d) if X & D == D and not X & A))
                            self.assertGreater(h*v*(1<<j), f.capacity)
                        count += 1
                fits.sort()
                self.assertEqual(fits[0], (f.target, g.mask ^ D))
                self.assertEqual(fits[1][0], f.baseline(g.k-1,1))
                def ask(A,v):
                    return direct_price(f, s, A, v)
                def control(j,v):
                    return direct_price(f, arrays[(1<<m)-1], ((1<<j)-1)<<m, v)
                line = []
                shape, entries, ok = pooled(f, lambda n,z,h: priority(rule,n,z), ask, control, line)
                self.assertTrue(ok)
                self.assertEqual((shape, entries),(g.shape(g.mask^D), f.target))
                record = layout(rank, "software-only", ["check",d,m,D,tapes])
                self.assertEqual(record[-1]["learned-paid"][-1], line)
        self.assertEqual(count,2912)

    def test_network_and_integer_projection(self):
        model = json.loads(Path("model/cancellation-net.json").read_bytes())
        labels = json.loads(Path("results/cancellation/training.json").read_bytes())
        for snap, expected in ((False,0),(True,67)):
            ok = 0
            for _, (n,i,p,q), offers, _ in labels["growing"]["history"]:
                x,y,z = offers[-1]
                self.assertEqual(z,1)
                w = deploy(model,n,p,q,snap)
                ok += (x*w[i] == y*w[i+1])
            self.assertEqual(ok,expected)

    def test_no_informative_sensor(self):
        s = Instrument.make(6,2,[[0]*5]*6)
        with self.assertRaisesRegex(ValueError,"no responsive instrument"):
            pooled(s, lambda n,z,h: CHANNELS, lambda a,b: 0, s.baseline)

    def test_inconsistent_verdict(self):
        s = Instrument.make(4,2,[[0]*3]*6)
        with self.assertRaisesRegex(ValueError,"sensor contradicts calibration"):
            pooled(s, lambda n,z,h: CHANNELS, lambda a,b: 0, s.baseline)

    def test_invalid_layout_input(self):
        for spec in [(3,1,[[1,0,1]]*6), (4,2,[[1]]*6),
                     (4,2,[[True,0,1]]*6), (4,2,[[1,0,1]]*5)]:
            with self.assertRaises(ValueError):
                Instrument.make(*spec)
