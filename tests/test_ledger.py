"""Independent discrete checks on cover search and arbitrary unknown labels."""
from itertools import combinations,product
from random import Random
from unittest import TestCase

from algofoundry.ledger import minimum_cover, necessary
from algofoundry.trace_fit import Trial


class LedgerTests(TestCase):
    def test_cover(self):
        rng=Random(31500)
        for k in range(1,10):
            labels=list(range(k))
            for _ in range(30):
                constraints=[]
                for j in range(rng.randrange(1,10)):
                    a={z:rng.randrange(1,3) for z in labels if rng.random()<.42}
                    if a:
                        constraints.append((rng.randint(1,min(4,sum(a.values()))),a))
                def works(q):
                    return all(sum(row.get(t,0) for t in q)>=n for n,row in constraints)
                answer=minimum_cover(constraints)
                self.assertTrue(works(answer))
                optimum=next(j for j in range(k+1) if any(works(z) for z in combinations(labels,j)))
                self.assertEqual(len(answer),optimum)
        with self.assertRaises(ValueError):
            minimum_cover([(3,{"a":1})])

    def test_valid_inequalities(self):
        def record(value):
            def entry(p,ok):
                return Trial((p,),((0,0),),ok,() if ok else ((0,0),))
            if not value:
                return (entry(0,True),)
            return entry(0,False),entry(1,value==1)
        rng=Random(717)
        for _ in range(120):
            values=[rng.randrange(3) for i in range(5)]
            runs=list(map(record,values))
            labels=[(i,z.path) for i,r in enumerate(runs) for z in r]
            old={t for t in labels if rng.random()<.4}
            spare=[t for t in labels if t not in old]
            current={t for t in spare if rng.random()<.3}
            skip=rng.randrange(len(runs))
            def forced(more):
                v=0
                for j,row in enumerate(runs):
                    if j==skip:
                        continue
                    for r in row:
                        if (j,r.path) not in old|more:
                            break
                        v+=int(not r.success)
                return v
            optimum=forced(current)
            if optimum>=forced(set(spare)):
                continue
            cuts=list(necessary(runs,old,current,skip,optimum))
            for subset in product((0,1),repeat=len(spare)):
                selected={t for t,v in zip(spare,subset) if v}
                if forced(selected)>optimum:
                    self.assertTrue(all(sum(row.get(t,0) for t in selected)>=rhs for rhs,row in cuts))
            self.assertTrue(all(sum(row.get(t,0) for t in current)<rhs for rhs,row in cuts))

    def test_ordered_log_and_label_barrier(self):
        from hashlib import sha256
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import json
        from tools.prepare_five import extract
        from verification import five
        root=Path("results/influence")
        raw=(root/"starting.json").read_bytes()
        rows=extract(root.parent)
        def encode(x):
            return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
        self.assertEqual(encode(rows),raw)
        self.assertEqual(sha256(raw).hexdigest(),five.DIGEST)
        entry=five.Restricted(rows[74])
        with self.assertRaisesRegex(ValueError,"unretained"):
            entry.trial(tuple(map(int,"01000")))
        entry.sealed=True
        with self.assertRaisesRegex(ValueError,"unretained"):
            entry.trial(tuple(map(int,"00000")))
        self.assertEqual(entry.seen,{})
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"combined.json"
            short=json.loads((root/"short"/p.name).read_bytes())
            short["first"][74]-=1
            short["first"][413]+=1
            p.write_bytes(encode(short))
            with self.assertRaisesRegex(ValueError,"different logged experiment"):
                five.audit["bind"](root/"full",p)
            self.assertEqual(rows[74]["observed"].pop(),["00011",False])
            rows[413]["observed"].append(["1011111",False])
            self.assertEqual(sum(len(z["observed"]) for z in rows),1683)
            p.write_bytes(encode(rows))
            with self.assertRaisesRegex(ValueError,"different starting ledger"):
                five.run(p)
