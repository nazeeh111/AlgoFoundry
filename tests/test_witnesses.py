import copy
from dataclasses import replace
from fractions import Fraction as Q
from pathlib import Path
import json
import unittest
from algofoundry.distinguish import Program,Span,expand,separate
from algofoundry.interaction import Algebra
from algofoundry.realize import fit
from algofoundry.hosts import program,total
from verification.witnesses import rank_replay,check_colors,certificate


def read(path):
    return json.loads(Path(path).read_bytes())


class TestWitness(unittest.TestCase):
    def test_echelon(self):
        rows=Span()
        self.assertTrue(rows.add((Q(3,7),0,1)))
        self.assertTrue(rows.add((1,4,0)))
        self.assertFalse(rows.add((10,28,7)))
        self.assertTrue(rows.add((0,0,1)))
        self.assertFalse(rows.add((1,1,7)))
        self.assertFalse(rows.add((0,0,0)))

    def test_nonunit_rejected(self):
        valid=fit(lambda p:1)[0] # component count
        bad=replace(valid,product=tuple(tuple(tuple(2*z for z in row) for row in a)
                     for a in valid.product),
                    up=tuple(tuple(Q(x,2) for x in row) for row in valid.up),
                    mark=tuple(tuple(Q(x,2) for x in row) for row in valid.mark))
        for p in ([-1],[-1,0],[-1,0,1,-1],[-1,0,0,1]):
            self.assertEqual(valid.response(p),bad.response(p))
        self.assertEqual(Program.of(valid).unit,valid.unit)
        with self.assertRaisesRegex(ValueError,"invalid algebra unit"):
            Program.of(bad)

    def test_histories_and_operands(self):
        item=read("results/radius.json")[3]
        rank_replay(item)
        changed=copy.deepcopy(item)
        changed["answer"]["nodes"][-1]["operands"]=[0]
        with self.assertRaisesRegex(ValueError,"number of edges"):
            rank_replay(changed)
        forged=copy.deepcopy(item)
        forged["answer"]["values"][0]+=1
        with self.assertRaisesRegex(ValueError,"wrong rank witness"):
            rank_replay(forged)
        pair=read("results/hosts.json")[0]
        check_colors(pair)
        pair["refinement"][0]+=1
        with self.assertRaisesRegex(ValueError,"incorrect color history"):
            check_colors(pair)

    def test_actual_graph(self):
        g,h=read("results/hosts.json")[0]["hosts"]
        found=separate(program(g),program(h))
        self.assertEqual(found["order"],13)
        self.assertEqual(certificate(g,h,1),13)
        p=expand(found)
        self.assertEqual(total(h,p)-total(g,p),8)
        with self.assertRaises(ValueError):
            expand(found,limit=12)

    def test_same_statistic(self):
        a=Algebra.load("model/interaction.json")
        b=Algebra.from_payload(read("results/interaction/matching.json")["classical"]["model"])
        self.assertNotEqual(a,b)
        self.assertFalse(separate(Program.of(a),Program.of(b))["different"])
