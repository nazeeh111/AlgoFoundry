"""Small fixtures only. No target calibration."""
from fractions import Fraction as F
from unittest import TestCase
from algofoundry.missing import Profile,expand
from verification.missing import certificate,system,actual,median,real_bound


class Missing(TestCase):
    def test_interval_and_median(self):
        for n in (4,5,6):
            p=Profile(n)
            rows=list(system(n))
            for C in (1,7,19):
                for v in ([F(j,8) for j in range(-32,3)]+
                          [-F(C*i*j,n*(i-1)*(j-1)) for i in range(2,n+1) for j in range(i+1,n+1)]):
                    keys=[(p.level(v,C,i),-i) for i in range(2,n+1)]
                    self.assertEqual(-min(keys)[1],p.valley(v,C))
                    for key in keys:
                        lo,hi=p.interval(v,C,-key[1])
                        self.assertEqual([i+2 for i,z in enumerate(keys) if z<=key],list(range(lo,hi+1)))
                    best,w,slope=p.real_row(v,C)
                    self.assertEqual(w,median(rows,v,C))
                    self.assertEqual(best,actual(rows,v,C,w))
                    for z in (w.__floor__(),w.__ceil__(),0):
                        self.assertEqual(p.cost(v,z,C),actual(rows,v,C,z))
                        self.assertEqual(p.cost(v,z,C),sum(map(abs,expand(n,C,v,z))))

    def test_brute(self):
        for n in (4,5,6):
            p=Profile(n)
            result,data=p.solve()
            self.assertGreater(data["queries"],0)
            target=certificate(result)
            rows=list(system(n))
            norm=real_bound(rows,*map(F,result["real"]))
            for a in range(result["bits"]+1):
                gain=1<<a
                cap=gain*norm*F(101,100)
                L=cap.__floor__()
                # Both outer coefficients have magnitude at most L.
                valid=any(actual(rows,v,gain,w)<=cap for v in range(-L,L+1)
                          for w in range(-L,L+1))
                self.assertEqual(valid,a==target["bits"])
            for field,value in (("real",["0","0"]),("integer",[0,0]),("bits",-1)):
                with self.assertRaises(ValueError):
                    certificate(dict(result,**{field:value}))
