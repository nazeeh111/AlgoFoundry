"""Independent finite expansions and adversarial certificates."""
from copy import deepcopy
from fractions import Fraction as F
from math import comb,isqrt
from unittest import TestCase
from algofoundry.compressed import Compressed,coefficients,evaluate,truncation
from algofoundry.missing import Profile
from verification.compressed import verify,limits,Table


class CompactObjectives(TestCase):
    def test_shifted_factorial_identity(self):
        for n in range(4,57):
            m=n//2
            scale,c=coefficients(n,m)
            for i in range(n+1):
                self.assertEqual(comb(n,m)*evaluate(c,(2*i-n)**2),scale*comb(n,i))
            for j in range(min(8,m)):
                z,d=coefficients(n,j)
                for i in range(m+1):
                    delta=comb(n,m)*evaluate(d,(2*i-n)**2)-z*comb(n,i)
                    if i+j>=m:
                        self.assertEqual(delta,0)
                    else:
                        self.assertGreater(delta*(-1)**j,0)

    def test_prefix_sums(self):
        for n,p in [(4,8),(7,16),(41,16),(89,8),(124,8),(199,16),(260,16),(517,8)]:
            e=Compressed(n,p)
            t=Table(n,e.K,e.J)
            s,c=coefficients(n,e.J)
            for lo,hi in [(e.lo,e.hi),(e.lo,n//2),(n//2+1,e.hi),(e.hi,e.hi)]:
                roots=[(i,evaluate(c,(2*i-n)**2)) for i in range(lo,hi+1)]
                D,A,B=e.stats(lo,hi)
                a,b,d=t.linear(lo,hi)
                self.assertEqual([4*e.scale*z for z in (a,b,d)],[-t.unit*B,-t.unit*A,t.unit*D])
                self.assertEqual(D*s,4*e.scale*sum(i*(i-1)*v for i,v in roots))
                self.assertEqual(A*s,4*e.scale*sum(i*(n-i)*v for i,v in roots))
                self.assertEqual(B*s,4*(n-1)*e.scale*sum((n-i)*(i-1)*v for i,v in roots))
            if not e.left:
                self.assertEqual(t.linear(0,0)[0]*4*e.scale,e.anchor*t.unit)

    def test_thresholds(self):
        for n in (4,5,7,10,25,65,199,260,516,775,1537):
            ref=Profile(n)
            src,_=ref.solve()
            e=Compressed(n,16)
            doc,_=e.solve()
            proof=verify(doc)
            self.assertEqual(proof["minimum"],src["bits"])
            self.assertEqual(proof["upper"],src["bits"])
            v,w=doc["integer"]
            C=1<<doc["upper"]
            self.assertLessEqual(ref.cost(v,w,C)*100,ref.optimum()[0]*C*101)
            for x,y in ((0,0),(v,w),(1,-1),(-2,43),(17,0)):
                # Restore true central mass and the omitted common scale.
                approx=F(e.cost(x,y,C)*comb(n,n//2),4*e.scale*n*(n-1))
                exact=ref.cost(x,y,C)
                self.assertLessEqual(abs(approx-exact),exact*e.error)

    def test_proof_tampering(self):
        doc,_=Compressed(1537).solve()
        for k,x in (("terms",2),("terms",doc["terms"]-1),("precision",7),("radius",5),
                    ("real",["0","1"]),("upper",19),("minimum",19),("integer",[0,0]),
                    ("integer",[0.0,1]),("medians",[[2],[2]]),("medians",[[],[]])):
            with self.subTest(k=k),self.assertRaises(ValueError):
                verify({**doc,k:x})
        d=deepcopy(doc)
        d["medians"][0].pop()
        with self.assertRaises(ValueError):
            verify(d)
        d=deepcopy(doc)
        d["upper"]+=1
        d["minimum"]+=1
        d["integer"]=[2*i for i in d["integer"]]
        with self.assertRaises(ValueError):
            verify(d)

    def test_short_input_large_exponents(self):
        doc,_=Compressed(199).solve()
        for t in ("1e100000000000000","1e-999999999999999","1/0002","0/0","1_000","2.5",
                  str(199**7),"1/"+str(199**6)):
            with self.subTest(t=t),self.assertRaises(ValueError):
                verify({**doc,"real":[t,"0"]})
        # Even with consistent depth fields, reject before forming 1<<N.
        n=(1<<40)+651
        with self.assertRaisesRegex(ValueError,"parameters"):
            verify({**doc,"width":n,"upper":n,"minimum":n})
        with self.assertRaisesRegex(ValueError,"insufficient approximation"):
            limits(1<<100,1<<38,2,isqrt(7*(1<<100)*((1<<38)+9)//10))

    def test_term_limit(self):
        for b in (4,9,20,37,63,128,1024):
            for p in (8,9,16,23,32):
                n=(1<<b)+b
                k,j=truncation(n,p)
                lo,hi=limits(n,p,j,k)
                self.assertTrue(1<lo<=F(101,100)<=hi)
