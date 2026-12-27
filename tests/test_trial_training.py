"""Brute force complete truth tables, online queries and affine order changes."""
from copy import deepcopy
from itertools import product
from random import Random
from unittest import TestCase

from algofoundry.center_fit import SENSORS,objective,optimize,pair
from algofoundry.small_fit import SmallFit
from algofoundry.trial_priority import DIM,contest,schedule
from algofoundry.trial_curves import TrainingEpisode,curve
from algofoundry.trial_certificate import evidence
from verification.trial_proofs import certify,transversals
from tests.test_center_fit import brute


def toy(rng,n=2):
    rows=[]
    for i in range(n):
        x={s:rng.randrange(3) for s in SENSORS}
        # Cover all three letters even when random cells repeat a pair.
        one=[[0,0,1],[1,2,0],[2,*rng.sample(range(3),2)]]
        two=[[j,*rng.sample(range(3),2)] for j in range(3)]
        rows.append(dict(unit=1,features=x,coords=list(range(3)),ranges=[one,two]))
    return rows


def target(rows,labels):
    w=brute(rows,labels,False)
    total=0
    for r,y in zip(rows,labels,strict=True):
        a,b=pair(r,w.select(r["features"]))
        total+=int(y[a])*(1+int(y[b]))
    return total,w


class Certification(TestCase):
    def test_all_truths_all_completions(self):
        for seed in (13,147):
            rows=toy(Random(seed))
            fit=SmallFit(rows)
            tables=[[list(bits[:3]),list(bits[3:])] for bits in product((False,True),repeat=6)]
            answers=[target(rows,t) for t in tables]
            for k,table in enumerate(tables):
                ep=TrainingEpisode([schedule(r) for r in rows],table,"x")
                self.assertEqual(answers[k],fit.solve(ep.bad))
                wrong=[i^k for i,v in enumerate(answers) if v!=answers[k]]
                optimum=min(bits.bit_count() for bits in range(64) if all(bits&z for z in wrong))
                doc=evidence(ep)
                self.assertEqual(optimum,doc["minimum"])
                self.assertEqual(optimum,certify(rows,table,doc)["queries"])
                corrupted=deepcopy(doc)
                corrupted["minimum"]+=1
                with self.assertRaises(ValueError):
                    certify(rows,table,corrupted)
                if doc["cuts"]:
                    corrupted=deepcopy(doc)
                    corrupted["cuts"][0]["guide"]=answers[k][1].export()
                    with self.assertRaises(ValueError):
                        certify(rows,table,corrupted)

    def test_intact_and_partially_observed(self):
        rng=Random(34)
        for n in (1,2,5,9):
            rows=toy(rng,n)
            small=SmallFit(rows)
            for _ in range(10):
                states=[{k:bool(rng.randrange(2)) for k in range(3) if rng.randrange(3)} for _ in rows]
                failed={(i,j) for i,s in enumerate(states) for j,k in s.items() if k}
                cost=[objective(r,s) for r,s in zip(rows,states,strict=True)]
                self.assertEqual(small.solve(failed),optimize(rows,cost)[:2])

    def test_exact_trial_counts_across_integer_crossings(self):
        rng=Random(190963)
        for trial in range(15):
            rows=toy(rng,6)
            labels=[[bool(rng.randrange(2)) for _ in range(3)] for _ in rows]
            seed="trial"+str(trial)
            ep=TrainingEpisode([schedule(r) for r in rows],labels,seed)
            base=[rng.randint(-6,6) for _ in range(DIM)]
            movement=[rng.randint(-2,2) for _ in range(DIM)]
            if trial==0:
                base=[0]*DIM
            if trial==1:
                movement=[0]*DIM
            events,_=ep.changes(base,movement,-8,8)
            goal=target(rows,labels)
            forecast=[value for a,b,value in curve(events,-8,8) for _ in range(a,b+1)]
            self.assertEqual(len(forecast),17)
            for tick,expected in enumerate(forecast,-8):
                seen=set()
                def ask(i,j):
                    self.assertNotIn((i,j),seen)
                    seen.add((i,j))
                    return labels[i][j]
                w=[a+b*tick for a,b in zip(base,movement,strict=True)]
                actual=contest([schedule(r) for r in rows],ask,w,seed=seed)
                self.assertEqual(actual["queries"],expected)
                self.assertEqual(expected,len(seen))
                self.assertEqual(goal[0],actual["loss"])
                self.assertEqual(goal[1].export(),actual["weights"])
            self.assertLessEqual(evidence(ep)["minimum"],min(forecast))

    def test_independent_cover_verifier(self):
        rng=Random(561)
        for _ in range(25):
            sets=[set(rng.sample(range(9),rng.randint(1,6))) for _ in range(15)]
            actual=transversals(sets)
            masks=[sum(1<<j for j in s) for s in sets]
            self.assertEqual(actual,min(k.bit_count() for k in range(512) if all(k&m for m in masks)))
