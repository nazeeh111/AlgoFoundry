"""Only software fixtures and previously exposed instruments. No scored draws."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest import TestCase

from algofoundry.boundary_signal import row as wall
from algofoundry.response_search import search
from bench.response_methods import (METHODS, preparation, prepare, ranking,
                                     trial, play, price)
from bench.response_panel import FAMILIES, instrument, parameters
from tools.response_lock import attempt, canonical, digest, verify_events
from verification import response_panel as independent
from verification.response_oracle import teaching


class Study(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trained = preparation()
        cls.control = independent.weights()

    def test_four_tiny_constructions(self):
        for family in FAMILIES:
            for index in (0,1,31,32,63):
                args = parameters("tiny-unit-test",family,index,0)
                self.assertEqual(args,independent.draw("tiny-unit-test",family,index,0))
                actual = instrument(family,args,5)
                self.assertEqual(actual,independent.generate(family,args,5))
                self.assertEqual(actual[0],[1])
                self.assertTrue(all(row[-1]==1 for row in actual))

    def test_independent_replay(self):
        cases = [[[1],[1,1]], [list(wall(i)) for i in range(21)]]
        cases.extend(teaching(family,2,22)
                     for family in ("translation","return","varying","partitions"))
        for matrix in cases:
            for cap in (59,97):
                billing = Counter()
                actual = json.loads(canonical(trial(matrix,cap,self.trained,billing)))
                self.assertEqual(set(billing),set(METHODS)|{"preparation"})
                independent.verify_trial(matrix,cap,self.control,actual)
                self.assertEqual(len(actual[-1]),22)
                self.assertTrue(all(len(x[0])<=4 for x in actual[-1].values()))
                self.assertTrue(all(x[-1][-1][0]==actual[2] for x in actual[-1].values()))
                for path,proof,_ in actual[-1].values():
                    self.assertNotIn(0,path)
                    self.assertNotIn(0,proof)
                    self.assertEqual(len(proof),len(set(proof)))

    def test_normal_execution(self):
        last = wall(20)
        one = trial([wall(i) for i in range(21)],59,self.trained)
        base,free,groups = prepare(last,59)
        self.assertEqual(base,free)
        self.assertEqual(one[:4],[4,[4,-1,13,1],2,2])
        policy = self.trained[0]["final"]
        paid = set()
        def inspect(j):
            self.assertNotIn(j,paid)
            paid.add(j)
            return price(groups[j],wall(j))[0]
        ranks = ranking("final",self.trained,last,groups,digest(last))
        path = play(groups,4,ranks,inspect,certify=False,adaptive=False)
        best,log = search(last,wall,policy,4)
        self.assertEqual(path,[x[0] for x in log])
        self.assertEqual(path,one[-1]["final"][0])
        self.assertEqual(best.reads,2)
        self.assertEqual(log[0][0],7)

    def test_detect_altered_certificates(self):
        matrix = [list(wall(i)) for i in range(21)]
        good = json.loads(canonical(trial(matrix,59,self.trained)))
        for mutation in ("missing","extra","changed_price","changed_program","paid_zero","wrong_floor"):
            bad = deepcopy(good)
            row = bad[-1]["final"]
            if mutation=="missing":
                row[1].pop()
            elif mutation=="extra":
                row[0].append(row[0][0])
            elif mutation=="changed_price":
                bad[4][0][2] += 1
            elif mutation=="changed_program":
                row[-1][0][3] += 1
            elif mutation=="paid_zero":
                row[0][0] = 0
            else:
                bad[3] += 1
            with self.subTest(mutation=mutation), self.assertRaises(ArithmeticError):
                independent.verify_trial(matrix,59,self.control,bad)

    def test_no_second_attempt(self):
        with NamedTemporaryFile(dir=".") as anchor:
            log = Path(anchor.name+".failed")
            with self.assertRaisesRegex(RuntimeError,"planned"):
                with attempt("tiny",log) as emit:
                    emit(["input","old",1])
                    raise RuntimeError("planned")
            with self.assertRaises(ValueError):
                verify_events("tiny",[],log)
            with self.assertRaises(FileExistsError):
                with attempt("tiny",log):
                    self.fail("replaced the first attempt")
            self.assertEqual(json.loads(log.read_bytes().splitlines()[-1]),["failure","RuntimeError"])
            self.assertEqual(log.read_bytes(), b'["start","tiny"]\n["input","old",1]\n["failure","RuntimeError"]\n')
            log.unlink()
            complete = Path(anchor.name+".ok")
            with attempt("tiny2",complete):
                pass
            verify_events("tiny2",[],complete)
            complete.unlink()

    def test_replay_guards_precede_generation(self):
        from bench import response_panel as target
        from hashlib import sha256
        from types import SimpleNamespace
        from unittest.mock import patch
        import zlib
        records = [[[str(i)],[]] for i in range(256)]
        raw = canonical(records)
        entries = [["start","fixture"]]
        for spec,res in records:
            entries.extend([["input",spec[0],digest(spec)],["result",spec[0],digest(res)]])
        entries.append(["complete","fixture"])
        payload = zlib.compress(raw)
        log = b"".join(map(canonical,entries))
        timing = canonical(dict(archive=sha256(raw).hexdigest(),process_ns=1000,
                                policies={m:1 for m in (*METHODS,"preparation")}))
        def fake(data):
            def read():
                if data is None:
                    raise FileNotFoundError("fixture")
                return data
            return SimpleNamespace(read_bytes=read)
        for p,l,t in ((None,None,None),(payload,None,None),(payload,b"",timing),
                      (payload,log[:-1],timing),(payload,log+b'["failure"]\n',timing),
                      (payload,canonical(["failure","fixture"]),timing),
                      (payload[:-4],log,timing),(payload,log,None)):
            with (patch.object(target,"RECORD",fake(p)),patch.object(target,"JOURNAL",fake(l)),
                  patch.object(target,"CLOCK",fake(t)),patch.object(target,"history",return_value="fixture"),
                  patch.object(target,"evaluate",side_effect=AssertionError("unrecorded draw")) as run,
                  patch("sys.argv",["panel"])):
                with self.assertRaises((FileNotFoundError,ValueError)):
                    target.main()
                run.assert_not_called()
        with (patch.object(target,"RECORD",fake(payload)),patch.object(target,"JOURNAL",fake(log)),
              patch.object(target,"CLOCK",fake(timing))):
            self.assertEqual(target.existing("fixture"),raw)

    def test_neural_arithmetic(self):
        from math import tanh
        from bench.response_methods import activation
        for i in range(-32000000,32000001,16931):
            v = activation(i)
            self.assertEqual(v,independent.rounded_signal(i))
            self.assertLessEqual(abs(v-round(tanh(i/2560000)*10**9)),1)
            self.assertEqual(v,-activation(-i))

    def test_strict_bound_and_support_proxy_can_disagree(self):
        # Synthetic counterexample at an already exposed order.
        from bench.response_methods import ranker
        n = 44
        from algofoundry.response_search import Action
        def item(t, p, low, support):
            f = [0]*47
            f[27] = round(256*low/3)
            f[23] = round(256*support/3)
            return Action(t,p,1,low,tuple([1]*(n+1)),tuple(f))
        one = item(42,11,1,44)
        two = item(43,13,2,3)
        bound = ranker("strict_floor",self.trained,n,"fixture")
        proxy = ranker("floor",self.trained,n,"fixture")
        self.assertGreater(bound(one),bound(two))
        self.assertLess(proxy(one),proxy(two))

    def test_registered_decisions_reject_every_tie(self):
        from tools.response_report import evaluate
        simulated = []
        for group in FAMILIES:
            for i in range(64):
                n = 45+i//2
                r = [2, [2,-1,3,1], 2, 0, [], {}]
                for mode in METHODS:
                    r[-1][mode] = [[], [], [[2,-1,3,1]]*3]
                simulated.append([[group+"-"+str(i), n],[r] if n<=60 else [r,r]])
        table, data = evaluate(simulated)
        self.assertFalse(any(json.loads(data)["flags"].values()))
        self.assertEqual(len(table.splitlines()), 1+20*len(METHODS))
        self.assertEqual(json.loads(data)["pairs"]["fixed"]["period"]["after_one"],[0,256,0])
