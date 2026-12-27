"""Check actual continuations, unranking, arbitrary splits, and packed code parameters."""
from itertools import combinations_with_replacement,product
from random import Random
from unittest import TestCase

from algofoundry.rice_summary import Codes
from algofoundry.rice_summary import (Band,answer,count_wide,counts,encode_state,extract,
                                       growth,merge,profile,realize)
from verification.rice_states import count,direct,exhaust,fingerprint,separator


class RiceWidths(TestCase):
    def test_all_prefix_and_continuation_classes(self):
        for n,b in ((1,1),(4,1),(2,2),(5,2),(4,3),(3,4)):
            levels=exhaust(n,b)
            for t,truth in enumerate(levels):
                check=counts(n,b,t)
                self.assertEqual(check,truth)
                for mode in (False,True):
                    codec=Codes(n,b,t,joint=mode)
                    self.assertEqual(codec.width,truth[int(mode)])
                    all_states={}
                    for x in combinations_with_replacement(range(1<<b),t):
                        z=extract(n,b,x,joint=mode)
                        f=fingerprint(n,b,x)
                        key=f if mode else f[0]
                        self.assertEqual(all_states.setdefault(key,z),z)
                        self.assertEqual(codec.unrank(codec.rank(z)),z)
                    self.assertEqual({codec.rank(s) for s in all_states.values()},set(range(codec.width)))
                    for i in range(codec.width):
                        z=codec.unrank(i)
                        self.assertEqual(extract(n,b,realize(n,b,t,z),joint=mode),z)
                    with self.assertRaises(ValueError):
                        codec.unrank(codec.width)

    def test_terminal_is_not_retained(self):
        joint=profile(2,2)["joint"]
        self.assertEqual(joint,dict(width=4,bits=2,peaks=[1],terminal=7,layers=[1,4,7]))
        self.assertEqual(profile(1,2)["joint"]["bits"],0)
        self.assertEqual([direct([x,0],2)[::-1] for x in range(4)],[(0,i) for i in range(2,6)])
        last=Codes(1,2,1,joint=True).unrank(encode_state(1,2,[3],joint=True))
        self.assertEqual(answer(1,last,joint=True),(1,3))

    def test_canonical_offset_with_no_neighbors(self):
        # All four input costs at this shift have a single index answer.
        self.assertEqual(extract(2,2,[2,2],joint=False),Band(0,(0,)))
        self.assertEqual(extract(2,2,[2,2],joint=True),Band(0,(4,)))
        self.assertEqual(Codes(2,2,2,joint=False).width,2)

    def test_distinguishing_witnesses(self):
        rng=Random(41881)
        for n,b in ((15,9),(64,16),(64,48)):
            for _ in range(120):
                t=rng.randint(1,n)
                x=tuple(rng.getrandbits(rng.randint(1,b)) for _ in range(t))
                y=tuple(rng.getrandbits(rng.randint(1,b)) for _ in range(t))
                a,c=fingerprint(n,b,x),fingerprint(n,b,y)
                if a==c:
                    continue
                suffix=separator(n,b,t,a,c)
                self.assertEqual(len(suffix),n-t)
                self.assertTrue(all(0<=u<1<<b for u in suffix))
                out1,out2=direct(x+suffix,b),direct(y+suffix,b)
                self.assertNotEqual(out1,out2)
                if a[0]!=c[0]:
                    self.assertNotEqual(out1[1],out2[1])

    def test_merge_and_joint_price(self):
        rng=Random(74992)
        for n,b in ((3,1),(3,3),(7,6),(17,32),(64,16)):
            trials=(product(range(1<<b),repeat=n) if n==3 else
                    (tuple(rng.getrandbits(rng.randrange(1,b+1)) for _ in range(n))
                     for _ in range(150)))
            for x in trials:
                gold=direct(x,b)
                for mode in (False,True):
                    a=rng.randrange(n+1)
                    c=rng.randint(a,n)
                    start,mid,end=(extract(n,b,g,joint=mode) for g in (x[:a],x[a:c],x[c:]))
                    head=merge(n,b,a,start,c-a,mid,joint=mode)
                    tail=merge(n,b,n-c,end,c-a,mid,joint=mode)
                    left=merge(n,b,c,head,n-c,end,joint=mode)
                    right=merge(n,b,a,start,n-a,tail,joint=mode)
                    self.assertEqual(left,right)
                    self.assertEqual(left,extract(n,b,x,joint=mode))
                    self.assertEqual(answer(n,left,joint=mode),gold[::-1] if mode else gold[1])

    def test_linear_tail_and_peak(self):
        for n in (1,2,3,8,11,16,32):
            anchor=2*n.bit_length()+1
            for t in {0,1,n//2,n-1,n}:
                for b in (anchor-1,anchor,anchor+3):
                    self.assertEqual(count(n,b,t),count_wide(n,b,t))
                if t<n:
                    a,c=counts(n,anchor,t)
                    e,f=counts(n,anchor+3,t)
                    self.assertEqual(e-a,3*growth(n,t))
                    self.assertEqual(f-c,e-a)
        big=profile(64,16)
        self.assertEqual([big[k]["width"] for k in ("index","joint")],[3660362,3988872])
        self.assertTrue(all(big[k]["peaks"]==[32] and big[k]["bits"]==22 for k in ("index","joint")))
        self.assertEqual(growth(64,63),359667)
