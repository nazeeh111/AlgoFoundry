"""Small instrument checks. The prospective suite is never materialized here."""
from unittest import TestCase
from unittest.mock import patch

from algofoundry.fields import suite
from algofoundry.influence import fresh
from algofoundry.marginal_trial import adaptive
from algofoundry.precision_search import prepare_problem,search
from algofoundry.two_attempts import Task
from bench.field_agents import Panel,Neighbors,extract


class FieldPolicies(TestCase):
    def test_first_two_visits(self):
        archive=[[k]*19+[k-2] for k in range(5)]
        panel=Panel(archive)
        self.assertEqual(len(panel.names),40)
        count=0
        for data in suite("fixtures",fixture=True):
            opt,root=prepare_problem(data["spec"])
            proof=search(opt,root)["proof"]
            t=Task(opt,proof["bits"])
            for prior,rule in panel.priors.items():
                with patch("algofoundry.marginal_trial.BUDGET",2):
                    events=adaptive(t.opt,t.gain,t.schedule,t.sensors,rule)["history"]
                if events[0]["success"]:
                    events=events[:1]
                if len(events)>1:
                    count+=1
                test=panel.run(t,"puct-"+prior,"fixtures",data["key"])["trials"]
                self.assertEqual(test,[dict(path="".join(map(str,v["choices"])),
                    coords=tuple(v["coords"]),cost=v["cost"],success=v["success"]) for v in events])
            rows,times=panel.compare(t,"fixtures",data["key"])
            self.assertEqual(len(rows),len(panel.names))
            self.assertEqual(sorted(times),sorted(rows))
            self.assertEqual(t.log,{})
            self.assertEqual(t.nodes,{})
            self.assertEqual(t.lookups,0)
            for name,log in rows.items():
                self.assertLessEqual(log["prefixes"],2*t.h-1)
                self.assertIn(len(log["trials"]),(1,2))
                if name!="portfolio":
                    self.assertEqual(log["distinct"],len(log["trials"]))
                for v in log["trials"]:
                    a=fresh([t])[0].submit(tuple(map(int,v["path"])))
                    self.assertEqual((a.cost,a.coords,a.success),(v["cost"],v["coords"],v["success"]))
            bad=fresh([t])[0]
            v=bad.submit((0,)*t.h)
            bad.submit((1,)*t.h)
            with self.assertRaisesRegex(ValueError,"budget"):
                extract(bad,[v],{})
        self.assertGreater(count,0)

    def test_neighbors(self):
        archive=[[0]*19+[v] for v in [-8,7,83,2,3,10]]
        engine=Neighbors(archive)
        self.assertEqual(engine.lookup([0]*19),(87,0))
        self.assertEqual(engine.lookup([1]*19),(87,19))
        with self.assertRaises(ValueError):
            Neighbors(archive[:3])

    def test_large_synthetic_and_degenerate_inputs(self):
        # Hand-built stress fixtures, unrelated to the held-out seed.
        from random import Random
        import json
        from bench.field_trial import measure
        from verification.field_panel import unknown,geometry,weights,replay,model_prior
        from algofoundry.scan_search import read
        import numpy as np
        rng=Random(13827)
        archive=read("results/field-memory.json")
        learned=weights()
        classic=model_prior()
        panel=Panel(archive)
        memory=np.asarray(archive,np.int64)
        for mode in ("ring","aperture","repeated"):
            ring=mode=="ring"
            n=16 if ring else 36
            channels=[(j*2,1+j%4) for j in range(8)] if ring else [
                       tuple(rng.randrange(4) for _ in range(n)) for _ in range(9)]
            if mode=="repeated":
                channels[2:]=[channels[0]]*7
            spec=dict(family="heat" if ring else "aperture",height=1 if ring else 6,
                      width=16 if ring else 6,target=tuple(rng.choice((-2,1,3)) for _ in range(n)),
                      noise=tuple(rng.randint(7,33) for _ in range(n+len(channels))),
                      tolerance="1/350",channels=tuple(channels))
            record,_=measure(dict(key=mode,spec=spec),"synthetic",panel)
            record=json.loads(json.dumps(record))
            self.assertEqual(record["status"],"success")
            doc=dict(record["reference"],spec=record["spec"])
            self.assertEqual(unknown(record,doc,learned),5)
            case=geometry(doc)
            for tag,z in record["agents"].items():
                replay(case,tag,z,classic,memory,"synthetic",mode,learned)
