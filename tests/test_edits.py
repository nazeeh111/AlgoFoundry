"""Regression tests for frozen tree programs, optimality certificates and their limits."""
from itertools import combinations,product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from algofoundry.edits import CODES,brute,certify,count,load,parse,shapes
from algofoundry.restrict import compile_forest,lake
from algofoundry.matrix import Matrix,validate


def read(path):
    return json.loads(Path(path).read_bytes())


def oracle(g,off):
    edges=[(u,v) for u,ns in enumerate(g) for v in ns if u<v and (u,v) not in off]
    for k in range(len(g)//2,0,-1):
        for choices in combinations(edges,k):
            if len({v for e in choices for v in e})==2*k:
                return k
    return 0


class EditedSums(unittest.TestCase):
    def test_models_are_optimizer_outputs(self):
        for path,folder,item in [
            ("contrast","contrast",lambda r:r[0]["versions"][-1]),
            ("second","second",lambda r:r["101"]["hidden"]["versions"][-1])]:
            self.assertEqual(read(f"model/{path}.json"),item(read(f"results/{folder}/learn.json")))
        self.assertEqual(read("model/second-edits.json"),
                         read("results/second/charges.json")["101"]["hidden"]["run"]["versions"][-1])
        self.assertEqual(read("model/edits.json"),read("results/edits/selected.json"))
        self.assertEqual(load(),(3,2,1,0))
        self.assertEqual(load("model/second-edits.json"),(1,2,0,1))

    def test_proof_and_invalid_models(self):
        self.assertEqual([i for i,c in enumerate(CODES) if certify(c)["exact"]],[25,58])
        for c in CODES:
            ref=certify(c)["counterexample"]
            if ref:
                p=parse(ref)
                self.assertLessEqual(len(p),5)
                self.assertNotEqual(count(p,c),brute(p))
        with TemporaryDirectory() as d:
            f=Path(d)/"bad.json"
            w=read("model/edits.json")
            w["code"][1]=0
            f.write_text(json.dumps(w))
            with self.assertRaisesRegex(ValueError,"checkpoint"):
                load(f)
            w["logits"][1]=[1.,0.,0.,0.]
            f.write_text(json.dumps(w))
            with self.assertRaisesRegex(ValueError,"uncertified"):
                compile_forest([[1],[0]],weights=f)

    def test_small_forests_and_all_cuts(self):
        for n in range(1,7):
            for tree in shapes(n):
                p=parse(tree)
                g=[[] for _ in range(n)]
                for i,v in enumerate(p[1:],1):
                    g[v].append(i)
                    g[i].append(v)
                mat=Matrix.sets("joint",[set(ns)|{i} for i,ns in enumerate(g)])
                for chosen in product(range(2),repeat=n-1):
                    off=[(p[j],j) for j,b in enumerate(chosen,1) if b]
                    result=compile_forest(g,off)
                    k=oracle(g,off)
                    validate(mat,result["program"])
                    self.assertEqual(result["minimum"],2*n-2-k)
                    self.assertEqual(len(result["matching"]),k)
                    self.assertTrue(set(result["matching"]).isdisjoint(off))
                    self.assertEqual(k,count(p,load(),[v for u,v in off]))
        self.assertEqual(compile_forest([[2],[],[0]])["minimum"],1)

    def test_real_cases(self):
        for i,target in [(14,[4,5,5,5]),(21,[6,6,6,7])]:
            graph,coords=lake("110m",i,"short")
            fixture=read(f"results/edit-examples/{i}.json")
            self.assertEqual(coords["name"],fixture["geometry"]["name"])
            for value,row in zip(target,fixture["outputs"],strict=True):
                c=compile_forest(graph,row["forbidden"])
                self.assertEqual(c["minimum"],value)
                self.assertEqual(json.loads(json.dumps(c)),row)
                alt=compile_forest(graph,row["forbidden"],weights="model/second-edits.json")
                self.assertEqual(alt["program"],c["program"])
                self.assertEqual(alt["bits"],[1-b for b in c["bits"]])

    def test_invalid_inputs(self):
        for bad in ([],[[0]],[[1],[]],[[1,1],[0]],[[1,2],[0,2],[0,1]]):
            with self.assertRaises(ValueError):
                compile_forest(bad)
        for p,off in (([],[]),([-1,1],[]),([-1,0],[0]),([-1,0],[2]),([-1,0],[True])):
            with self.assertRaises(ValueError):
                count(p,load(),off)
        for bad in ([(1,1)],[(0,9)],[(0,-1)]):
            with self.assertRaises(ValueError):
                compile_forest([[1],[0]],bad)
        for code in ("","()()",")(","(()","(a)"):
            with self.assertRaises(ValueError):
                parse(code)


if __name__=="__main__":
    unittest.main()
