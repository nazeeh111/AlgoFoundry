"""Mutate actual development cases, bids, timers, signs and proof receipts."""
from copy import deepcopy
from itertools import product
from unittest import TestCase
from zipfile import ZipFile
import runpy

from bench.tile_results import test as signed,verdict
from tools.tile_files import contents,DEV,inventory

panel=runpy.run_path("verification/tile_panel.py")
results=runpy.run_path("verification/tile_results.py")
identity=runpy.run_path("verification/tile_identity.py")
catalog=panel["records"]


class Statistics(TestCase):
    def test_closed_tails_and_zeros(self):
        for d in ([],[0,0],[1,1,2],[1,-3,2,0,3,1,1],[-6,2,-4]):
            sample=[x for x in d if x]
            count=sum(sum(s*x for s,x in zip(signs,sample))>=sum(d)
                      for signs in product((-1,1),repeat=len(sample)))
            item=signed(d)
            self.assertEqual(item["numerator"],count)
            self.assertEqual(item["denominator"],1<<len(sample))
            self.assertEqual(item,results["tail"](d))

    def test_conjunction_and_strict_comparison(self):
        # Synthetic comparison records only. No generation of study inputs.
        names={p for p in results["BILLS"]+results["STAGES"]+results["CONTROLS"]+
               results["EXTRAS"]+["mixed","learned"]}
        families=("rotor","cross")
        groups={f+suffix:{"comparisons":{a:{m:signed([1]*6) for m in ("price","loss16")}
                for a in names-{"learned"}}} for f in families for suffix in ("","-shift")}
        def check():
            flags=verdict(groups,families)
            self.assertEqual(flags,results["decide"](groups,names,"learned"))
            return flags
        self.assertTrue(check()["combined"])
        for which,who,col,claim in (("rotor","impact","price","transfer"),
                ("cross","support","price","weights"),("cross","update-6","price","history"),
                ("cross","mixed","price","chronology"),("rotor","near","loss16","quality"),
                ("rotor-shift","hybrid","price","shifted"),("cross","forced","price","panel")):
            row=groups[which]["comparisons"][who]
            old=row[col]
            row[col]=dict(old,numerator=1,denominator=20)
            self.assertFalse(check()[claim])
            self.assertFalse(check()["combined"])
            row[col]=old


class RealInputs(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arc=ZipFile(DEV)
        cls.root=contents(cls.arc,False)
        cls.parse=staticmethod(catalog["parse"])
        cls.record=cls.parse(cls.root/"catalog/line-00.json")
        cls.receipt=cls.parse(cls.root/"certificate.json")
        cls.verified=cls.parse(cls.root/"checked.json")
        cls.report=cls.parse(cls.root/"report.json")

    @classmethod
    def tearDownClass(cls):
        cls.arc.close()

    def test_canonical(self):
        self.assertEqual(len(inventory(False)),44)
        self.assertEqual(len(set(inventory(True))),len(inventory(True)))
        example=self.record
        row=example["rows"][0]
        cal=example["table"][0]
        catalog["schema"](row,cal)
        with self.assertRaisesRegex(ValueError,"row schema"):
            catalog["schema"](dict(row,size=float(row["size"])),cal)
        with self.assertRaisesRegex(ValueError,"charge schema"):
            catalog["schema"](row,dict(cal,failed=[int(q) for q in cal["failed"]]))
        paths,h=catalog["menus"](row["kind"],row["n"],row["weights"],row["capacity"])
        catalog["verify_chart"](row,paths,h)
        altered=deepcopy(row)
        altered["ranges"][0][0][1]=altered["ranges"][0][0][2]
        with self.assertRaises(ValueError):
            catalog["verify_chart"](altered,paths,h)

    def test_label_inversion_before_disclosure(self):
        from bench.tile_panel import compile_group
        for key,_ in self.receipt["registry"]:
            doc=self.parse(self.root/("catalog/"+key+".json"))
            other=deepcopy(doc)
            for row in other["table"]:
                row["failed"]=[not x for x in row["failed"]]
            for row in other["rows"]:
                # The actor must also be blind to these domain labels.
                row["n"]=-1
                row["kind"]="removed"
                row["weights"]=[]
            a,b=panel["Batch"](doc),panel["Batch"](other)
            self.assertTrue(a.bad and all(x!=y for x,y in zip(a.bad,b.bad,strict=True)))
            self.assertEqual(a.wire,b.wire)
            self.assertEqual(a.wire,compile_group(doc)[0])
            self.assertEqual(a.wire,compile_group(other)[0])

    def test_identity_ignores_renaming(self):
        row=self.record["rows"][0]
        changed=deepcopy(row)
        for modes in changed["ranges"]:
            for step in modes:
                step[1]+=31
                step[2]+=31
        identity_fn=identity["signature"]
        self.assertEqual(identity_fn(row),identity_fn(changed))
        changed["ranges"][0][0][0]+=1
        self.assertNotEqual(identity_fn(row),identity_fn(changed))

    def test_early_or_repeat_payment(self):
        trace=self.parse(self.root/"logs/impact.json")["groups"]["line-00"]
        batch=panel["Batch"](self.record)
        batch.gather({"impact":trace})
        for path in ([False]+trace["path"][1:],trace["path"]+[trace["path"][0]]):
            with self.assertRaisesRegex(ValueError,"purchases"):
                batch.gather({"impact":dict(trace,path=path)})
        shift=deepcopy(trace)
        shift["states"][0][0]=1
        with self.assertRaisesRegex(ValueError,"snapshot"):
            batch.gather({"impact":shift})
        with self.assertRaisesRegex(ValueError,"state schema"):
            batch.gather({"impact":dict(trace,probes=True)})

    def test_totals(self):
        run=results["audit"]
        def verify(checked,report):
            return run(self.receipt,checked,self.root/"logs",report,self.parse(self.root/"overlap.json"))
        self.assertEqual(verify(self.verified,self.report),self.parse(self.root/"verdict.json"))
        mixed=self.parse(self.root/"overlap.json")
        mixed["overlap"]["history"]["repeated_groups"]=1
        with self.assertRaisesRegex(ValueError,"overlap"):
            run(self.receipt,self.verified,self.root/"logs",self.report,mixed)
        wrong=deepcopy(self.verified)
        wrong["groups"]["line-00"]["support"]["curve"][2][0]+=1
        with self.assertRaisesRegex(ValueError,"inconsistent"):
            verify(wrong,self.report)
        wrong=deepcopy(self.report)
        wrong["groups"]["ball"]["comparisons"]["direct"]["price"]["numerator"]+=1
        with self.assertRaisesRegex(ValueError,"comparison"):
            verify(self.verified,wrong)
        tag=deepcopy(self.verified)
        tag["measurements"]["hash"]=tag["measurements"]["near"]
        with self.assertRaisesRegex(ValueError,"clock"):
            verify(tag,self.report)
        with self.assertRaisesRegex(ValueError,"snapshot"):
            verify(dict(self.verified,budgets=[0,8,15,32,64]),self.report)
