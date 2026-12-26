"""Do the partial measurements suffice to fit the decision rules?"""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json

from algofoundry.blend import learn
from algofoundry.screen import Input,evidence
from algofoundry.unpriced import separate,table,unpriced_blend,unpriced_gate
from algofoundry.train_correction import prepare
from algofoundry.two_attempts import Task
from bench.unpriced import collect,inputs


class Unpriced(TestCase):
    def test_no_oracle_and_mixture(self):
        rows=json.loads(Path("results/correction-inputs.json").read_bytes())
        cases=[next(r for r in rows if r["key"]==key)
               for key in ("0-000","2-050","cycle-06-05-unequal","block-05-10-unequal")]
        tasks={r["key"]:prepare(r) for r in cases}
        ids=[(k,format(i,f"0{t.h}b")) for k,t in tasks.items() for i in range(1<<t.h)]
        with patch.object(Task,"submit",side_effect=AssertionError("terminal query")), \
                patch.object(Task,"rank_rows",side_effect=AssertionError("opened feedback")):
            sample=collect(tasks,ids)
            fitted,report=unpriced_blend(sample)
            matrix=table(sample)
            gates=[unpriced_gate(matrix,k) for k in (1,2,3)]
            self.assertGreaterEqual(report["ambiguous"],3)
            self.assertTrue(all(not t.nodes for t in tasks.values()))
            with self.assertRaisesRegex(ValueError,"repeated"):
                collect(tasks,[ids[0],ids[0]])
        values=[tasks[k].submit(tuple(map(int,p))).cost for k,p in ids]
        oracle,detail=learn(list(zip(sample,values,strict=True)))
        self.assertEqual(fitted,oracle)
        self.assertEqual(report["unresolved"],sum(d["unresolved"] for d in detail))
        for row,(mask,_) in matrix.items():
            self.assertEqual(mask,sum(1<<i for i,x in enumerate(sample) if evidence(row,x)))
        for gate,miss in gates:
            labels=[gate.evaluate(x)[0] for x in sample]
            self.assertEqual(labels.count(None),miss)
            for y,x,q in zip(labels,sample,values,strict=True):
                if y is not None:
                    self.assertEqual(y,q<=x.limit)

    def test_both_sides_and_boundaries(self):
        # Constant curves with integral values exactly at K and K+1.
        sample=[Input((3*n,)*12,3,8) for n in (8,9)]
        groups=separate(sample)
        self.assertEqual(list(groups[1]),[1])
        self.assertEqual(list(groups[-1]),[0])
        fit,report=unpriced_blend(sample)
        self.assertEqual(report["unresolved"],0)
        self.assertEqual([fit.evaluate(x)[0] for x in sample],[True,False])
        with self.assertRaisesRegex(ValueError,"empty"):
            table([])
        with self.assertRaisesRegex(ValueError,"fit size"):
            unpriced_gate(table(sample),0)
        # One inflated negative half-step breaks the response inequalities.
        with self.assertRaisesRegex(ValueError,"conflicting"):
            separate([Input((0,100)+(0,)*10,1,1)])

    def test_extra_fields_refused(self):
        rows=json.loads(Path("results/correction-inputs.json").read_bytes())
        rows[0]["answers"]=[True]
        with patch("bench.unpriced.read",return_value=rows):
            with self.assertRaisesRegex(ValueError,"additional training input"):
                inputs()
