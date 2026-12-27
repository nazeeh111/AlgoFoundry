"""Small exhaustive comparisons and checks at rational discontinuities."""
from dataclasses import asdict
from fractions import Fraction as F
from itertools import product
from random import Random
from unittest import TestCase
import runpy

from algofoundry.center_fit import Guide,SENSORS,fit
from algofoundry.centering import Chart,Window,CHARTS
from algofoundry.fields import Field
from algofoundry.response_solver import real
from bench.centering_data import encode


def brute(rows,failed,reverse):
    unit = rows[0]["unit"]
    actions = sorted(product(CHARTS,range(2*unit+1)),
                     key=lambda a:(abs(a[1]-unit),CHARTS.index(a[0]),a[1]))
    candidates = [Guide(None,None,a,a,unit) for a in actions]
    gates = []
    for i,name in enumerate(SENSORS):
        x = sorted(r["features"][name] for r in rows)
        for k in range(1,len(rows)):
            if x[k-1]!=x[k]:
                gates.append((abs(2*k-len(rows)),i,k,name,(x[k-1]+x[k])//2))
    for *_,name,t in sorted(gates):
        candidates.extend(Guide(name,t,a,b,unit) for a,b in product(actions,repeat=2))
    def loss(w):
        total = 0
        for r,oracle in zip(rows,failed,strict=True):
            g,tick = w.select(r["features"])
            i,j = next(q[1:] for q in r["ranges"][CHARTS.index(g)] if tick<=q[0])
            if oracle[i]!=reverse:
                total += 1+int(oracle[j]!=reverse)
        return total
    return min(candidates,key=loss)


class ExactUpdates(TestCase):
    def test_complete_parametric_minimum(self):
        rng = Random(581)
        audit = runpy.run_path("verification/center_fit.py")
        for _ in range(12):
            unit = 2
            rows = []
            labels = []
            for i in range(4):
                spans = [[[k,*rng.sample(range(5),2)] for k in range(5)] for _ in CHARTS]
                x = {f:rng.randrange(3) for f in SENSORS}
                rows.append(dict(features=x,unit=unit,coords=list(range(5)),ranges=spans))
                labels.append({j:bool(rng.randrange(2)) for j in range(5)})
            for reverse in (False,True):
                method = "opposite" if reverse else "conditional"
                actual = brute(rows,labels,reverse)
                called = set()
                def ask(i,j):
                    self.assertNotIn((i,j),called)
                    called.add((i,j))
                    return labels[i][j]
                w,known,log = fit(rows,ask,inverted=reverse)
                self.assertEqual(w,actual)
                self.assertEqual(Guide.load(w.export()),w)
                self.assertEqual(sum(map(len,known)),len(called))
                sub = [{} for r in rows]
                for item in log:
                    expected = audit["cheapest"](rows,[r["features"] for r in rows],sub,method,unit)
                    self.assertEqual(expected,{k:item[k] for k in expected})
                    for i,j,v in item["asks"]:
                        sub[i][j] = bool(v)
                self.assertEqual(known,sub)
                initial = [{k:v for k,v in row.items() if v==reverse} for row in labels]
                def extra(i,j):
                    self.assertNotIn(j,initial[i])
                    return labels[i][j]
                warm = fit(rows,extra,initial=initial,inverted=reverse)
                for name in ("weights","loss","floor"):
                    self.assertEqual([r[name] for r in log],[r[name] for r in warm[2]])

    def test_tie_at_negative_half_and_integer(self):
        for a,t,d in product(range(-9,10),range(-3,4),(1,2,5,8)):
            state = Window(0,10)
            p,q = state.options(a,t,d)
            for tick in range(state.stop+1):
                y = F(a+t*tick,d)
                self.assertEqual(p,round(y))
                self.assertEqual({p,q},{y.__floor__(),y.__floor__()+1})

    def test_geometry_and_representability(self):
        spec = Field("heat",1,7,(0,1,1,1,1,0,0),(2,5,3,4,5,3,4,4,10,21),
                     ((0,1),(3,1),(5,2)),"1/20")
        opt = real(spec)[0]
        unit,bits = 12,5
        for name in CHARTS:
            chart = Chart.build(opt,bits,name,unit)
            expanded = [p for a,b,p in chart.segments() for k in range(a,b+1)]
            self.assertEqual(len(expanded),2*unit+1)
            support = {}
            for tick,pair in enumerate(expanded):
                self.assertEqual(chart.cell(tick,tick)[1],pair)
                policy = Guide(None,None,(name,tick),(name,tick),unit)
                self.assertEqual(policy.candidates(opt,bits),pair)
                proposals = list(policy.propose(opt,bits))
                self.assertTrue(1<=len(proposals)<=2)
                for result in proposals:
                    self.assertEqual(spec.test(result["row"],1<<bits),result["cost"])
                live = [()]
                for j,(v,d) in enumerate(chart.centers):
                    new = []
                    for path in live:
                        y = F(sum(a*b for a,b in zip(v,(1,tick,*path),strict=True)),d)
                        options = [round(y)] if j==spec.size-1 else [y.__floor__(),y.__floor__()+1]
                        new.extend(path+(z,) for z in options)
                    live = new
                for path in live:
                    coords = tuple(path[chart.order.index(j)] for j in range(spec.size))
                    support.setdefault(coords,set()).add(tick)
                for proposal in pair:
                    self.assertIn(tick,support[proposal.coords])
            for z,allowed in support.items():
                span = chart.represents(z)
                self.assertEqual(set(range(span[0],span[1]+1)),allowed)
            self.assertIsNone(chart.represents((99999,)*spec.size))
        src = dict(spec=asdict(spec),bits=bits,key="test-only")
        with self.assertRaises(ValueError):
            encode(dict(src,price=5),unit)
        with self.assertRaises(ValueError):
            Guide.load(dict(policy.export(),extra=1))
        with self.assertRaises(ValueError):
            Guide(None,None,("dual",4),("dual",4),1)


    def test_minimum_depth_example(self):
        from algofoundry.design_filter import design,read,WEIGHTS
        reader=runpy.run_path("verification/instruments.py")
        r=read("examples/light-band.json")
        p=read("examples/light-band-proof.json")
        self.assertEqual(r,dict(spec=p["spec"],bits=p["bits"]))
        self.assertEqual(reader["verify"](p),11)
        w=read(WEIGHTS)
        got=design(r,w)
        self.assertEqual(got,read("examples/light-band-answer.json"))
        self.assertTrue(got["success"])
        trial=got["trials"][0]
        self.assertNotEqual(trial["row"],p["x"])
        val=reader["physical"](r["spec"],reader["system"](r["spec"]),8,trial["row"])
        self.assertEqual(F(val,256),F(799,16))
        lo=design(dict(r,bits=7),w)
        self.assertFalse(lo["success"])
        self.assertEqual(len(lo["trials"]),2)
