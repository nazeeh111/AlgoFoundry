"""Counterfactual, chronological, arithmetic and inference-budget checks."""
from math import factorial
from unittest import TestCase

from algofoundry.round_space import exchange,Request
from algofoundry.round_model import Actor,start,encode
from algofoundry.round_controls import DIRECT,Memory,direct
from algofoundry.round_trial import experiments,attempt,resolve
from algofoundry.rounding import frame,proposal,FEATURES
from algofoundry.round_dag import collect
from algofoundry.round_exact import polytope,threshold
from algofoundry.round_sparse import Sparse,grammar,weights
from algofoundry.round_source import SOURCE
from algofoundry.train_round import schedule
from bench.round_agents import compare,AGENTS
from verification.round_proof import verify


class Tests(TestCase):
    def test_replay_counts(self):
        for seed in (101,503):
            a,b,c=[schedule(seed,t,96,16) for t in ("learn","flat","reverse")]
            self.assertNotEqual(a,b)
            self.assertNotEqual(a,c)
            for j in range(96):
                self.assertEqual(sorted(a[j::96]),sorted(b[j::96]))
                self.assertEqual(a[j::96],c[j::96][::-1])
            self.assertEqual(schedule(seed,"broken",96,16),a)
            self.assertEqual(schedule(seed,"linear",96,16),a)
            self.assertEqual(schedule(seed,"evolve",96,16),a)

    def test_sparse(self):
        rules=list(grammar())
        self.assertEqual(len(rules),12240)
        self.assertEqual(len({tuple(weights(c)) for c in rules}),len(rules))
        v=[0]*len(FEATURES)
        self.assertEqual(Sparse(weights(rules[0]))([v,v]),0)

    def test_tiny_agents(self):
        a=Actor(encode(start(173)))
        short=Sparse(weights(next(grammar())))
        actors=dict(initial=a,final=a,middle=a,uniform="first",tournament="tournament",short=short)
        for name,spec in list(experiments(SOURCE,True))[:2]:
            opt=exchange(spec)
            g=polytope(opt)
            r=resolve(opt,g)
            self.assertIsNotNone(r["bits"])
            self.assertEqual(verify(r["proof"]),r["nodes"])
            f=frame(opt)
            gain=1<<r["bits"]
            trials,prices=compare(name,opt,gain,actors,SOURCE)
            self.assertEqual(set(trials),set(AGENTS))
            for key,d in trials.items():
                self.assertGreater(prices[key]["cpu"],0)
                self.assertEqual(len(d["history"]),factorial(spec.size))
                if key in actors:
                    p=proposal(opt,f,gain,actors[key])
                    self.assertEqual(d["history"][0]["cost"],p["cost"])
                for rec in d["history"]:
                    x=spec.construct(rec["coords"],gain)
                    self.assertEqual(spec.test(x,gain),rec["cost"])
                    self.assertEqual(rec["success"],rec["cost"]<=opt.limit*gain)
                if key!="portfolio":
                    self.assertEqual(len({tuple(x["order"]) for x in d["history"]}),6)
            for rule in DIRECT:
                record=direct(opt,gain,rule)
                self.assertEqual(spec.test(record["x"],gain),record["cost"])
                trial=threshold(g,fast=lambda C:attempt(opt,f,C,rule))
                self.assertEqual(trial["bits"],r["bits"])

    def test_retrieval(self):
        o=exchange(Request("derivative",5,4,noise=(2,4,7,3,2,2,5,4,5,3)))
        f=frame(o)
        records=[collect(o,C,f) for C in (127,251,769)]
        memory=Memory([[records]])
        one=attempt(o,f,127,memory)
        two=attempt(o,f,127,memory)
        self.assertEqual(one,two)
        self.assertEqual(one["distances"],9*len(memory.keys))
        self.assertGreaterEqual(one["matches"],4)
