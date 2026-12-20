"""Source, numerical and adversarial checks for learned branch selection."""
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from algofoundry.scan_search import save
from algofoundry.slices import options,meter
from algofoundry.section_trial import validate_existing,examine,Lookahead
import numpy as np
from algofoundry.slices import Run
from algofoundry.slice_data import Experiments
from algofoundry.section_model import D,Rule,SHAPES,encode,decode
from algofoundry.signal import geometry,Spec
from algofoundry.train_section import initial,objective,sequence,dataset
from algofoundry.section_trial import solve,Bounded,Exhausted,BUDGET,Memory


class SectionTest(unittest.TestCase):
    def test_projection_charges(self):
        stats=meter()
        self.assertEqual(options([([2,1],0,0)],(0,),1,stats),())
        self.assertEqual(stats["projections"],1)
        g=geometry(Spec(2,6,(1,2,3)))
        points=g.points
        axes=options(points,tuple(range(g.spec.size)),1<<9)
        seen=[]
        def record(child,free,gain,counters):
            out=options(child,free,gain,counters)
            self.assertEqual(len(out),len(free))
            seen.append(len(child)*len(free))
            return out
        obj=Lookahead(g)
        with patch("algofoundry.section_trial.options",side_effect=record):
            obj.plan(points,axes,1<<9)
        self.assertEqual(len(seen),len(axes))
        self.assertGreater(len(seen),1)
        self.assertEqual(sum(seen),obj.totals["projections"])

    def test_resume_identity(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            spec=Spec(2,4,(1,))
            info=dict(actors=["tail"],seed="a"*40)
            save(root/"inputs.json",info)
            known,_=examine("tiny",spec,{"tail":"tail"},"a"*40)
            save(root/"tiny.json",known)
            before={p.name:p.read_bytes() for p in root.iterdir()}
            validate_existing(root,info,[("tiny",spec)])
            for meta,task in ((dict(info,seed="b"*40),spec),(info,Spec(2,4,(1,2)))):
                with self.assertRaises(ValueError):
                    validate_existing(root,meta,[("tiny",task)])
            self.assertEqual(before,{p.name:p.read_bytes() for p in root.iterdir()})

    def test_limit_and_disagreement(self):
        spec=Spec(2,4)
        report=solve(geometry(spec),"corner",max_bits=0)
        self.assertEqual(report["status"],"bit-limit")
        self.assertGreater(report["work"]["visited"],0)
        def fake(g,who):
            if who=="limit":
                return report
            return dict(result=dict(bits=(2 if who=="correct" else 3),
                        x=[1,0,-2,0,1]),status="success",work=meter(),trace=[])
        agents={k:k for k in ("correct","wrong","limit")}
        with patch("algofoundry.section_trial.solve",side_effect=fake):
            row,_=examine("synthetic",spec,agents,"f"*40)
        self.assertIsNone(row["bits"])
        self.assertEqual(row["errors"]["thresholds"],{"correct":2,"wrong":3})
        self.assertEqual(set(row["methods"]),set(agents))
        self.assertEqual(row["methods"]["limit"]["work"],report["work"])
        self.assertEqual(examine("next",spec,{"correct":"corner"},"f"*40)[0]["bits"],2)

    def test_gradient(self):
        rng=np.random.default_rng(101)
        x=rng.normal(size=(4,6,D))
        costs=np.array([[3,5,3,4,0,0],[18,9,22,15,4,0],[1,3,5,9,11,45],[102,256,3,0,0,0]])
        mask=costs>0
        w=initial(503)
        _,g=objective(w,x,costs,mask,"severe")
        for key,value in w.items():
            for i in np.ndindex(value.shape):
                old=value[i]
                value[i]=old+1.e-5
                plus=objective(w,x,costs,mask,"severe")[0]
                value[i]=old-1.e-5
                minus=objective(w,x,costs,mask,"severe")[0]
                value[i]=old
                self.assertAlmostEqual((plus-minus)/2.e-5,g[key][i],delta=1.e-7)
        altered=x.copy()
        altered[~mask]=1.e6
        loss,grad=objective(w,altered,costs,mask,"severe")
        self.assertEqual(loss,objective(w,x,costs,mask,"severe")[0])
        for k in g:
            np.testing.assert_array_equal(g[k],grad[k])

    def test_input_subset_and_stream(self):
        src=Path("results/section-source")
        x,y,m,l=dataset(src)
        blind=dataset(src,True)[0]
        self.assertEqual(np.bincount(l).tolist(),[127,349,577])
        self.assertTrue(np.all(blind[:,:,[12,16,17]]==0))
        for seed in (101,211,307,401,503):
            original=sequence(l,seed,"learn",16)
            flat=sequence(l,seed,"flat",16)
            self.assertFalse(np.array_equal(original,flat))
            for j in range(16):
                self.assertEqual(sorted(a.tobytes() for a in original[j::16]),
                                 sorted(a.tobytes() for a in flat[j::16]))
        self.assertTrue((x!=0).any())
        self.assertEqual(x.shape[:2],m.shape)
        self.assertTrue((y[m]>0).all())

    def test_failures_and_censoring(self):
        g=geometry(Spec(8,13))
        trial=Experiments(g,"tail")
        out=trial.solve()
        self.assertEqual(out["result"]["bits"],11)
        for z in trial.examples:
            counts=z["work"]
            incumbent=counts[z["free"].index(z["axis"])]
            self.assertTrue(incumbent[-1])
            for a,b,c,ok in counts:
                if not ok:
                    self.assertGreaterEqual(a+c,4*(incumbent[0]+incumbent[2]))
        bounded=Bounded(g,"first")
        bounded.totals["blends"]=BUDGET["blends"]
        with self.assertRaises(Exhausted):
            bounded.solve()

    def test_charge_first_child(self):
        for spec in (Spec(3,6,(1,)),Spec(3,6,(1,2,3)),Spec(5,10),Spec(8,15)):
            region=geometry(spec)
            look=solve(region,"lookahead")
            self.assertEqual(look["status"],"success")
            self.assertEqual(look["result"]["bits"],solve(region,"tail")["result"]["bits"])
            self.assertGreaterEqual(look["work"]["sections"],look["work"]["previews"])
            self.assertGreaterEqual(look["work"]["previews"],look["work"]["decisions"])

    def test_selection_cannot_change_feasibility(self):
        g=geometry(Spec(3,6,(1,2)))
        correct=Run(g,"corner").solve()["result"]["bits"]
        for name in SHAPES:
            w=initial(211)
            w[name].fill(-4.5)
            response=solve(g,Rule(encode(w)))
            self.assertEqual(response["result"]["bits"],correct)
        memory=Memory(Path("results/section-source"))
        self.assertEqual(solve(g,memory)["result"]["bits"],correct)
        self.assertGreater(memory.distances,0)
        bad=encode(initial(101))
        bad["matrix"][0][0]=float("inf")
        with self.assertRaises(ValueError):
            decode(bad)


if __name__=="__main__":
    unittest.main()
