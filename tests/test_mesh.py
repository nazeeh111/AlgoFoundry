"""Small exact circuits, adversarial geometry and broken generalizations."""
from decimal import Decimal
from functools import lru_cache
from itertools import product
from struct import pack,unpack
import json
import unittest

from algofoundry.boundary import MODEL
from algofoundry.cactus_compiler import squares
from algofoundry.grow_test import field
from algofoundry.mesh import clean,triangulate,dual,compile_tree,line_graph,problem
from algofoundry.mesh_trial import leaf,order
from verification.mesh import program,planar


def tree_from_prufer(seq):
    """All labeled trees on n vertices occur once as words of length n-2."""
    n=len(seq)+2
    g=[set() for _ in range(n)]
    live=set(range(n))
    for i in range(len(seq)+1):
        u=min(live-set(seq[i:]))
        live.remove(u)
        v=seq[i] if i<len(seq) else next(iter(live))
        g[u].add(v)
        g[v].add(u)
    return g


@lru_cache(maxsize=16384)
def optimum(masks):
    """Backwards synthesis by every possible disjoint split. No matching theorem."""
    if not masks:
        return 0
    x=max(masks,key=lambda v:(v.bit_count(),v))
    rest=masks-{x}
    y=(x-1)&x
    best=10**6
    while y:
        z=x^y
        if z>y:
            sub=rest|{v for v in (y,z) if v.bit_count()>1}
            best=min(best,1+optimum(sub))
        y=(y-1)&x
    return best


class Mesh(unittest.TestCase):
    def test_labeled_trees(self):
        model=json.loads(MODEL.read_bytes())
        once=dict(model,program=dict(model["program"],rounds=1))
        tested=0
        for n in range(2,7):
            for word in product(range(n),repeat=n-2):
                if any(word.count(v)>2 for v in word):
                    continue
                g=tree_from_prufer(word)
                p,picks,_=compile_tree(g,audit=True)
                program(p,g)
                self.assertEqual(len(picks),len(leaf(g)))
                _,h=line_graph(g)
                self.assertEqual(field(once,h),field(model,h))
                for rev in (False,True):
                    self.assertEqual(len(order(h,"closure",model,rev)),len(picks))
                if n<=5:
                    rows=frozenset(sum(1<<v for v in (ns|{i})) for i,ns in enumerate(g))
                    self.assertEqual(len(p["ops"]),optimum(rows))
                tested+=1
        # 1 + 3 + 16 + (125 - 5) + (1296 - 6 - 120)
        self.assertEqual(tested,1310)

    def test_diagonal_multiplicity_and_ties(self):
        star=[{1,2,3},{0},{0},{0}]
        with self.assertRaisesRegex(ValueError,"entry in three"):
            squares(problem(star,"star"))
        p,_,_=compile_tree(star)
        program(p,star)
        self.assertEqual(len(p["ops"]),5)
        p["ops"][0][0]=p["ops"][0][1]
        with self.assertRaises(ValueError):
            program(p,star)
        # Removing ears in index order is legal. Reverse priority takes 2--3 first.
        path=[{3},{2},{1,3},{0,2}]
        _,g=line_graph(path)
        self.assertEqual([len(order(g,"first",None,r)) for r in (False,True)],[2,1])

    def test_shapes_and_rejections(self):
        ring=[(0,0),(1,0),(2,0),(2,0),(2,3),(1,1),(0,3),(0,0)]
        pts,scale=clean([tuple(map(Decimal,v)) for v in ring])
        self.assertEqual((len(pts),scale),(5,0))
        for coords in (pts,pts[::-1]):
            for mode in ("short","long"):
                faces=triangulate(coords,mode)
                self.assertEqual(len(dual(coords,faces)),3)
                with self.assertRaises(ValueError):
                    dual(coords,faces[:2]+[faces[0]])
        bow=[(0,0),(1,1),(1,0),(0,1)]
        self.assertEqual(clean([tuple(map(Decimal,v)) for v in bow])[1],"self-intersection")
        with self.assertRaises(ValueError):
            planar(bow,[(0,1),(2,3)])
        for g in ([],[{0}],[{1},set()],[set(),set()],[{1,2},{0,2},{0,1}],
                  [{1,2,3,4},{0},{0},{0},{0}]):
            with self.assertRaises(ValueError):
                compile_tree(g)
        p,_,_=compile_tree([set()])
        program(p,[set()])

    def test_float32_counterexample(self):
        def add(x,y):
            return unpack("f",pack("f",x+y))[0]
        a,b,c=-(2**24),2**24,1
        self.assertEqual(add(add(b,a),c),1)
        self.assertEqual(add(add(b,c),a),0)


if __name__=="__main__":
    unittest.main()
