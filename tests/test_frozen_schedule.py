"""Ensure shared-weight workers keep case state separate and refuse drift."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from bench.frozen_schedule import DiskLayers,process,read,run


class CheckBatches(TestCase):
    def test_byte_validation(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            def work(engine,group):
                return {group[0]:dict(x=group[-1])},dict(tokens=13)
            jobs=[("000.json",["a",1.234]),("001.json",["b",1.23456])]
            with patch("bench.frozen_schedule.run_one",work):
                process(None,jobs,root,root/"time",2,False)
                process(None,jobs[::-1],root,None,2,True)
                self.assertEqual(read(root/"frozen/001.json"),{"b":{"x":1.23456}})
                with self.assertRaisesRegex(ValueError,"different comparison"):
                    process(None,[("001.json",["b",1.23457])],root,None,2,True)
                with self.assertRaisesRegex(ValueError,"concurrent"):
                    process(None,jobs,root,root/"time",2,False)

    def test_layer_identity(self):
        with TemporaryDirectory() as path:
            params=np.array([[1.,-1.],[.5,0]],np.float32)
            saved=DiskLayers(path)
            saved.append([params])
            self.assertFalse(saved[0][0].flags.writeable)
            with self.assertRaisesRegex(ValueError,"projection differs"):
                DiskLayers(path).append([params+1])

    def test_fresh_timing_destination(self):
        # The first write is a load receipt and precedes process().
        from types import SimpleNamespace
        directory="bench.frozen_schedule."
        with TemporaryDirectory() as tmp, patch(directory+"Model"), \
                patch(directory+"Engine",return_value=SimpleNamespace(common={"branch":59})), \
                patch(directory+"schedule",return_value=[("000.json",[])]), \
                patch(directory+"process",return_value={"files":["000.json"]}), \
                patch.dict("os.environ",{k:"1" for k in (
                    "OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","VECLIB_MAXIMUM_THREADS")}):
            base=Path(tmp)
            timing=base/"new"/"timing"
            self.assertFalse(timing.exists())
            run(None,base,timing,"fixtures",2,fixture=True)
            receipt=read(timing/"qwen-load-000.json")
            self.assertEqual(receipt["starts_at"],"000.json")
            self.assertEqual(read(timing/"concurrent-000.json")["workers"],2)
