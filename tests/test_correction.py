"""Real filter tests, corrupted histories and exact deletion effects."""
from pathlib import Path
from random import Random
from itertools import product
from unittest import TestCase

from algofoundry.deletions import refits
from algofoundry.influence import stability,reach
from algofoundry.train_correction import prepare, read, split, strip, digest_model, propose, fit
from algofoundry.trace_fit import encode, point
from algofoundry.two_attempts import Policy, START, EXPLORE, interpolate, Segment
from bench.correction_delete import omit, Repeat
from verification.correction import Replay, derive


class ObservedTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=read("results/correction-inputs.json")
        cls.policy=Policy.load(read("model/correction.json"))
        cls.refs=read("results/correction/references.json")

    def test_redaction(self):
        self.assertEqual(strip(Path("results")),self.rows)
        self.assertEqual(len(split(self.rows)[0]),189)
        for values in (dict(self.rows[0],answer=5), dict(self.rows[0],spec=self.rows[4]["spec"])):
            with self.assertRaises(ValueError):
                split([values,*self.rows[1:]])

    def test_real_geometry(self):
        for i in (0,24,52,90,150,191,233,268,383,451,486,512,583,630):
            row=self.rows[i]
            task=prepare(row)
            independent=Replay(self.refs[i]["proof"])
            result=list(task.propose(self.policy))
            self.assertEqual(tuple(a.path for a in result),independent.run(self.policy.export()))
            self.assertLessEqual(len(task.nodes),2*task.h-1)
            self.assertEqual(len(task.log),len(result))
            for p in result:
                estimate=independent.trial(p.path)
                self.assertEqual((p.row,p.cost,p.coords),(tuple(estimate["row"]),estimate["cost"],tuple(estimate["coords"])))
                if not p.success:
                    self.assertEqual(task.rank_rows(p.path),estimate["rank"])
                for j in range(task.h):
                    self.assertEqual(task.split(p.path[:j]).features,independent.expand(p.path[:j])[0])

    def test_replay_and_interpolation(self):
        src=[prepare(self.rows[i]) for i in (0,24,52,90,601)]
        m=Segment(START,EXPLORE,top=13)
        for t in src:
            complete=encode(reach(m,t).values(),13)
            for x,y in product(range(14),repeat=2):
                a=interpolate(START,EXPLORE,x,y,13)
                actual=list(t.propose(a))
                loss=sum(not r.success for r in actual)
                self.assertEqual(point(complete,x,y),(loss,1))
                self.assertEqual([r.path for r in actual],[r.path for r in m.play(t,x,y)])
        with self.assertRaises(ValueError):
            interpolate(START,EXPLORE,-1,0)
        with self.assertRaises(ValueError):
            Policy.load({"branch":[0],"priority":[0],"scale":1})

    def test_newton_and_isolation(self):
        ids=(24,52,56,63,112,157)
        base=[prepare(self.rows[i]) for i in ids]
        src=[Repeat(t) for t in base]
        fit(src,START,EXPLORE)
        self.assertTrue(any(t.feedback for t in base))
        unseen=Repeat(base[0])
        self.assertFalse(unseen.log)
        with self.assertRaises(ValueError):
            unseen.rank_rows(next(iter(base[0].log)))
        model,sizes=propose(src,"continuous")
        independent={i:Replay(self.refs[i]["proof"]) for i in ids}
        logs={i:list(t.log) for i,t in zip(ids,src)}
        cert,z=derive(independent,logs)
        self.assertEqual(sizes,z)
        self.assertEqual(model,Policy.load(cert))

    def test_influence_exact(self):
        rng=Random(9292)
        series=[prepare(self.rows[i]) for i in (24,52,56,63,203,214,250,361,500,630)]
        for v in (EXPLORE,self.policy,Policy.axis("opposite","inverse")):
            s=Segment(START,v,top=17)
            groups=[encode(reach(s,t).values(),17) for t in series]
            for _ in range(5):
                sample=rng.sample(groups,6)
                fits=refits(sample,17)
                effect=stability(sample,fits,17)
                scores=[]
                for x,y in product(range(18),repeat=2):
                    loss=[point(g,x,y)[0] for g in sample]
                    if sum(loss)!=fits[0].loss:
                        continue
                    gaps=[sum(loss)-c-u.loss for c,u in zip(loss,fits[1:])]
                    self.assertEqual(sum(gaps),effect["total_gap"])
                    scores.append(sum(1 for g in gaps if g))
                self.assertEqual([min(scores),max(scores)],[effect["disrupted"][k] for k in ("least","most")])

    def test_restricted_deletion_fixture(self):
        # The six-row fixture is separate from the all-case refits.
        rows=[self.rows[i] for i in (24,52,56,63,112,157)]
        names=[r["key"] for r in rows]
        source={r["key"]:prepare(r) for r in rows}
        stages=[names[:4],names[4:]]
        z=omit(rows,stages,source,[],0,cold=True)
        self.assertEqual(z["history"][-1]["cases"],5)
        self.assertEqual(z["history"][-1]["model"],digest_model(Policy.load(z["model"])))
        self.assertGreaterEqual(len(z["prediction"]),1)
