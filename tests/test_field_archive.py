"""Assembly must use complete fixed batches, compare all overlaps and fail closed."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from algofoundry.scan_search import read,save
from bench.field_archive import assemble


class Assembly(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        orig,other,self.dest=[Path(temp.name)/s for s in ("original","replay","dest")]
        self.orig,self.other=orig,other
        keys=[f"{fam}-{i}" for fam in ("heat","aperture") for i in range(12)]
        for path in (orig,other):
            for area in ("field","timing"):
                for part in ("cases","frozen"):
                    (path/area/part).mkdir(parents=True)
            save(path/"field/run.json",dict(fixtures=True,keys=keys))
            save(path/"timing/qwen-load-000.json",dict(worker=path.name))
        save(orig/"timing/load.json",{})
        for k in keys:
            stamp=orig/"field/cases"/(k+".json")
            save(stamp,{"key":k})
            save(orig/"timing/cases"/stamp.name,{"digest":sha256(stamp.read_bytes()).hexdigest()})
        self.batch(orig,"000",0)

    def batch(self,where,name,value):
        p=where/"field/frozen"/(name+".json")
        save(p,{"logit":value})
        save(where/"timing/frozen"/p.name,dict(digest=sha256(p.read_bytes()).hexdigest(),worker=where.name))

    def test_paired_inputs_and_late_replication(self):
        with self.assertRaisesRegex(ValueError,"not ready"):
            assemble(self.orig,self.other,self.dest)
        self.batch(self.other,"001",1.37)
        assemble(self.orig,self.other,self.dest)
        mark=self.dest/"timing/selection.json"
        self.assertEqual(read(mark)["from_replay"],["001.json"])
        self.batch(self.orig,"001",1.37)
        assemble(self.orig,self.other,self.dest)
        self.assertEqual(read(self.dest/"timing/frozen/001.json")["worker"],"replay")
        for tag in ("audit","summary"):
            for p in (self.orig,self.dest):
                save(p/"field"/(tag+".json"),{"fixed":True})
        assemble(self.orig,self.other,self.dest,True)
        receipt=read(self.dest/"timing/replication.json")
        self.assertEqual(receipt["duplicate"]["001.json"]["worker"],"original")

    def test_use_first_complete_original_and_reject_drift(self):
        self.batch(self.orig,"001",1.37)
        assemble(self.orig,self.other,self.dest)
        self.assertFalse(read(self.dest/"timing/selection.json")["from_replay"])
        self.batch(self.other,"001",1.370000001)
        with self.assertRaisesRegex(ValueError,"different logits"):
            assemble(self.orig,self.other,self.dest)
        (self.other/"field/frozen/001.json").write_text("{}\n")
        with self.assertRaisesRegex(ValueError,"stale batch"):
            assemble(self.orig,self.other,self.dest)
