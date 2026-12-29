"""End-to-end decisions, certificate checks and lower-bound pruning."""
from itertools import product
from pathlib import Path
from unittest import TestCase
import json

from algofoundry.boundary_signal import row, prepare
from algofoundry.response_search import (PRIMES, FEATURES, Program, actions, after, compile_program,
                                         key, search, valid)
from verification.response_oracle import possible, teaching


def model():
    return json.loads(Path("model/response.json").read_bytes())


def invert(rows, signals):
    out = []
    for k, y in enumerate(signals):
        out.append(tuple(a-sum(rows[k][j]*out[j][i] for j in range(k)) for i,a in enumerate(y)))
    return out


class Search(TestCase):
    def test_example(self):
        calls = []
        def inspect(j):
            calls.append(j)
            return row(j)
        program, log = search(row(20), inspect, model())
        self.assertEqual(calls,[7])
        self.assertEqual(log,[(7,(2,13,4),2)])
        self.assertEqual(program,Program(2,13,7,4,((18,9),(20,4))))
        program.check(row(20), row(7))
        matrix = [row(i) for i in range(21)]
        for a,b in product(range(3),repeat=2):
            goals = [(1,0,0)]*21
            goals[7] = tuple(2*int(k==a) for k in range(3))
            goals[20] = tuple(-int(k==b) for k in range(3))
            z = invert(matrix,goals)
            taps = []
            def read(i):
                taps.append(i)
                return z[i]
            self.assertEqual(program.select(read), b)
            self.assertEqual(taps,[18,20])

    def test_all_legal_symbols(self):
        for p in PRIMES:
            for u in range(1,p):
                seen = {}
                possible_collision = False
                for a,b,c,d in product((-2,-1,1,2),(-2,-1,1,2),range(2),range(2)):
                    signal = tuple((a*int(i==c)+b*u*int(i==d))%p for i in range(2))
                    possible_collision |= seen.setdefault(signal,d) != d
                    if valid(u,p):
                        scores = [min(v,p-v) for v in signal]
                        self.assertGreater(scores[d], scores[1-d])
                self.assertEqual(valid(u,p), not possible_collision)

    def test_floor_and_integer_features(self):
        for family in ("coupled","partitions","walk","translation","return","bessel"):
            source = teaching(family,2,20)
            for cap in (13,59,127):
                base, opts = actions(source[-1], cap)
                price,m,_,independent = possible(source[-1], cap)
                self.assertEqual((base.reads,base.period),(price,m))
                self.assertEqual([(a.p,a.time,a.features,a.lower) for a in opts],independent)
                for opt in opts:
                    t,p,z = opt.time,opt.p,opt.terminal
                    lower,u = after(opt,source[t])
                    self.assertGreaterEqual(lower,opt.lower)
                    actual = compile_program(source[-1],p,t,u,source[t])
                    self.assertEqual(lower,actual.reads)
                    # Some monic completion attains each floor under the
                    # contract, regardless of other unseen earlier rows.
                    v = next((j for j in range(1,p) if valid(j,p) and (j*z[t]+1)%p==0),
                             next(j for j in range(1,p) if valid(j,p)))
                    test = [(-x*v)%p for x in z[:t]]+[1]
                    self.assertEqual(after(opt,test)[0],opt.lower)

    def test_exhaustive_calibration(self):
        for n in range(1,16):
            matrix = teaching("varying",2,n)
            costs = [sum(bool(x%p) for x in matrix[-1]) for p in (3,4,5,7,11,13)]
            for t in range(n):
                for p in (11,13):
                    for u in range(1,p):
                        if valid(u,p):
                            costs.append(sum((u*x+(matrix[t][i] if i<=t else 0))%p!=0
                                             for i,x in enumerate(matrix[-1])))
            best, log = search(matrix[-1], matrix.__getitem__, model(), budget=n, cap=13)
            self.assertEqual(best.reads,min(costs))
            self.assertEqual(len(log),len({x[0] for x in log}))

    def test_mutations_and_zero_budget(self):
        fit = model()
        def reject(i):
            self.fail("unauthorized access")
        x,path = search(row(20), reject, fit, budget=0)
        self.assertEqual((x.reads,path),(4,[]))
        x.check(row(20))
        for mutation in (dict(fit,weights=[True]*len(FEATURES)),dict(fit,scale=10),
                         dict(fit,features=fit["features"][::-1])):
            with self.assertRaises(ValueError):
                key(mutation)
        for bad in ([1,0],[1,True],[],[1.0,1]):
            with self.assertRaises(ValueError):
                actions(bad)
        with self.assertRaises(ValueError):
            search(row(20), lambda i: [1], fit)
        with self.assertRaises(ValueError):
            Program(2,13,7,4,((18,1),(20,4))).check(row(20),row(7))
        with self.assertRaises(ValueError):
            Program(2,13,7,1,((18,12),(20,1)))
        with self.assertRaises(ValueError):
            prepare(11,397)
