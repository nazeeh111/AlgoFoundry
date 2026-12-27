"""Adversarial acquisition-order cases and pretest guardrails."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json

from algofoundry.trial_priority import contest,descriptors
from verification.order_panel import calendar,flip,inspect,passed
from tools import air_lock


class StudyControls(TestCase):
    def test_simulated_rejection_tie(self):
        def row(stop):
            return dict(unit=32768,features=dict(mean=0,smallest=0,largest=0,spread=0),
                        ranges=[[[x,0,1],[65536,1,0]] for x in (32768,stop)])
        rows=[row(32765),row(32766)]
        self.assertEqual([descriptors(r)[0][13] for r in rows],[4999,4999])
        seed="0"*40+"/2013-09-pm25"
        labels=[[True,False],[False,False]]
        r=contest(rows,lambda i,j:labels[i][j],"impact",seed=seed)
        path=[a for z in r["history"] for a in z["queries"]]
        self.assertEqual((path[0][:2],len(path)),([1,0],4))
        d=dict(weights=r["weights"],loss=r["loss"],
               actors=dict(impact=dict(path=path,simulations=r["simulations"])))
        self.assertEqual(inspect(rows,labels,{"impact":"impact"},seed,d)["actors"]["impact"]["price"],4)
        d["actors"]["impact"]["path"]=path[1:]
        with self.assertRaises(ValueError):
            inspect(rows,labels,{"impact":"impact"},seed,d)

    def test_complete_months(self):
        roster=[]
        for k in range(8,50):
            for name,n in [("pm25",12),("dewpoint",6+int(k<30))]:
                tag=f"{2013+k//12}-{k%12+1:02}-{name}"
                roster.append((tag,[0]*n,[0]*n))
        calendar(sorted(roster))
        for bad in (roster[:1],roster[2:],roster[::2],roster+[roster[0]]):
            with self.assertRaises(ValueError):
                calendar(sorted(bad))
        bad=deepcopy(roster)
        bad[1][1].pop()
        with self.assertRaises(ValueError):
            calendar(sorted(bad))
        with self.assertRaises(ValueError):
            passed({},["hash"])

    def test_calendar_dependence(self):
        a=flip([1]*6+[0]*36)
        b=flip([3,3]+[0]*12)
        self.assertEqual(64*a["tail"],a["denominator"])
        self.assertEqual(4*b["tail"],b["denominator"])
        self.assertEqual(a["favorable"],6)

    def test_revision_binding(self):
        fake="3"*40
        doc=air_lock.snapshot(fake)
        for valid in (True,False):
            proposed=deepcopy(doc)
            if not valid:
                proposed["files"]["model/trial-order.json"]="0"*64
            with patch.object(Path,"read_text",return_value=fake), \
                 patch.object(air_lock,"snapshot",return_value=doc), \
                 patch.object(Path,"read_bytes",return_value=json.dumps(proposed).encode()):
                if valid:
                    self.assertEqual(air_lock.verify(fake),fake)
                else:
                    with self.assertRaises(ValueError):
                        air_lock.verify(fake)
                with self.assertRaises(ValueError):
                    air_lock.verify("4"*40)
