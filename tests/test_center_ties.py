"""All minimizers including unseen integer gaps, and both target extremes."""
from itertools import product
from random import Random
from unittest import TestCase
import runpy
from algofoundry.center_fit import SENSORS,Guide,constant
from algofoundry.center_ties import optimal,Transfer
from algofoundry.centering import CHARTS


def enumerate_small(x,scores,top):
    actions=list(product(CHARTS,range(2*top+1)))
    def bill(w):
        vals=[]
        for i,r in enumerate(x):
            mode,t=w.select(r)
            vals.append(scores[i][CHARTS.index(mode)][t])
        return sum(vals)
    options = [constant(a,top) for a in actions]
    for col in SENSORS:
        values={r[col] for r in x}
        for t in range(min(values),max(values)):
            options.extend(Guide(col,t,a,b,top) for a,b in product(actions,repeat=2))
    pairs = [(bill(o),o) for o in options]
    best = min(a for a,v in pairs)
    return [o for a,o in pairs if a==best]


def actions(item):
    return {(CHARTS[g],k) for g,a,b in item for k in range(a,b+1)}


class Ties(TestCase):
    def test_oracle_inclusive(self):
        rng = Random(420)
        decoder = runpy.run_path("verification/center_ties.py")
        for repeat in range(16):
            h=1
            x=[{k:rng.randrange(6) for k in SENSORS} for j in range(5)]
            y=[{k:rng.randrange(-2,9) for k in SENSORS} for j in range(7)]
            scores=[[[0 if repeat==0 else rng.randrange(3) for t in range(3)]
                     for g in range(2)] for i in x]
            events=[[[ (j,v) for j,v in enumerate(row)] for row in item] for item in scores]
            increments=[[[ (j,v-(row[j-1] if j else 0)) for j,v in enumerate(row)
                           if v!=(row[j-1] if j else 0)] for row in item] for item in scores]
            model=optimal(x,events,h)
            self.assertEqual(model,decoder["reconstruct"](x,increments,h))
            expected=enumerate_small(x,scores,h)
            self.assertEqual(len(expected),model["all_cuts"])
            found={constant(a,h) for a in actions(model["fixed"])}
            for b in model["boxes"]:
                for a,c in product(actions(b["low"]),actions(b["high"])):
                    found.update(Guide(b["feature"],t,a,c,h)
                                 for t in range(b["cut"][0],b["cut"][1]+1))
            self.assertEqual(found,set(expected))
            goals=[[[rng.randrange(3) for t in range(3)] for g in range(2)] for _ in y]
            rows=[dict(features=r,loss=[[[i,i,c] for i,c in enumerate(v)]
                                       for v in target]) for r,target in zip(y,goals,strict=True)]
            def expense(w):
                records=[w.select(r) for r in y]
                return sum(z[CHARTS.index(g)][tick] for (g,tick),z in zip(records,goals,strict=True))
            result=Transfer(rows).evaluate(model)
            for key,func in (("minimum",min),("maximum",max)):
                want=func(map(expense,expected))
                self.assertEqual(want,result[key]["cost"])
                self.assertEqual(want,expense(Guide.load(result[key]["weights"])))
