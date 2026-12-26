"""Compare native tie extrema with exhaustive enumeration of small tables."""
from itertools import combinations,permutations
from pathlib import Path
from random import Random
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory
from unittest import TestCase,SkipTest
import os

from algofoundry.read_memory import synthesize
from bench.memory_range import solve


def brute(train,test,root,bound,k):
    d=len(train[0][0])
    levels=sorted({x[root] for x,h in train+test})
    orders=[(root,*p) for p in permutations([i for i in range(d) if i!=root])]
    def stop(seq,hits):
        pos={value:idx+1 for idx,value in enumerate(seq)}
        return min((max(pos[i] for i in range(d) if h&(1<<i)) for h in hits),default=d)
    extremes=[]
    for points in combinations(levels[:-1],k):
        low=min(levels)-1
        lo=hi=cost=0
        for end in (*points,levels[-1]):
            def scores(group):
                sample=[h for x,h in group if low<x[root]<=end]
                return [sum(stop(seq,h) for h in sample) for seq in orders]
            a=scores(train)
            b=scores(test)
            if min(a)==0:
                break
            t=[target for source,target in zip(a,b) if source==min(a)]
            cost+=min(a)
            lo+=min(t)
            hi+=max(t)
            low=end
        else:
            if cost==bound:
                extremes.extend([lo,hi])
    return min(extremes),max(extremes)


class TieRange(TestCase):
    @classmethod
    def setUpClass(cls):
        fixed=os.environ.get("AF_RANGE_BINARY")
        if fixed:
            cls.exe=Path(fixed)
        else:
            cxx=which(os.environ.get("CXX","c++"))
            if not cxx:
                raise SkipTest("C++20 unavailable")
            d=TemporaryDirectory()
            cls.addClassCleanup(d.cleanup)
            cls.exe=Path(d.name)/"orders"
            run([cxx,"-std=c++20","-Wall","-Wextra","-pedantic","kernels/memory_range.cpp",
                 "-o",str(cls.exe)],check=True)

    def test_forced_and_free_gaps(self):
        # Changing which side of zero is used affects only the target.
        train=[((-5,0,0),(3,)),((6,0,0),(5,))]*3
        test=[((0,0,0),(3,)),((1,0,0),(5,)),((7,0,0),())]
        plan=synthesize(train)
        got=solve(self.exe,train,test,plan)
        self.assertEqual([got[z]["cost"] for z in ("best","worst")],[7,8])

    def test_all_orders_and_all_distinct_cuts(self):
        rng=Random(729511)
        checked=varied=0
        for _ in range(45):
            d=rng.choice((3,4,5))
            root=rng.randrange(d)
            cols=[i for i in range(d) if i!=root]
            def vector(t):
                return tuple(t if j==root else rng.randrange(-3,4) for j in range(d))
            train=[(vector(2*i),(1<<root|1<<rng.choice(cols),)) for i in range(-2,3)]
            if rng.randrange(2):
                train.append((vector(0),(1<<root|1<<rng.choice(cols),)))
            # Alternative and nested supports, out-of-range values,
            # identical readings and unresolved paths in the target.
            test=[(vector(rng.randrange(-7,8)),tuple(sum(1<<k for k in rng.sample(range(d),
                    rng.randrange(2,d+1))) for j in range(rng.randrange(4)))) for i in range(7)]
            fit=synthesize(train)
            if not fit["exact"]:
                continue
            checked+=1
            got=solve(self.exe,train,test,fit)
            expected=brute(train,test,root,fit["second_lower"],fit["minimum_cuts"])
            self.assertEqual(tuple(got[k]["cost"] for k in ("best","worst")),expected)
            varied+=int(expected[0]!=expected[1])
        self.assertGreater(checked,10)
        self.assertGreater(varied,5)

    def test_reject_invalid_shapes_and_singletons(self):
        for example in (b"-1 0 1\n",b"3 0 1\n42 2 1 0\n1 1\n",b"3 0 2\n0 2 1 0\n1 3\n0 2 1 0\n1 5\n"):
            self.assertNotEqual(run([str(self.exe)],input=example,capture_output=True).returncode,0)

class RangeAudit(TestCase):
    def test_incomplete_optimum_list(self):
        from verification.memory_range import m,read,validate_gaps
        repo=Path("results")
        bank=m["bank"](repo)
        fit=read(repo/"read-order/balanced.json")
        rows=[bank[tuple(i)] for i in read(repo/"unpriced/balanced.json")["inputs"]]
        report=read(repo/"read-order-check.json")["verified"]["balanced"]
        self.assertEqual(len(report["optimal_gaps"]),2)
        report["optimal_gaps"].pop()
        with self.assertRaisesRegex(ValueError,"incomplete or altered"):
            validate_gaps(rows,fit,report)
