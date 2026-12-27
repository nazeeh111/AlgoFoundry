from itertools import repeat
from random import Random
from unittest import TestCase

from algofoundry.air_chart import chart,endpoints,sweep
from algofoundry.rice_codec import ORDER,errors,frame,parameter,reduced,restore
from algofoundry.trial_priority import schedule,descriptors
from verification.rice_states import direct


class PilotCoding(TestCase):
    def test_roundtrips_and_width_ties(self):
        rng=Random(119)
        for seq in [(-32768,32767,0,32767,-32768)*23,(None,)*31,(-10,10,None,0,30),
                    (-1,),tuple([None,0,1,2,None]*33),
                    tuple(rng.randrange(-32768,32768) if rng.randrange(4) else None for _ in range(151))]:
            for j in ORDER:
                packet,costs=frame(seq,j)
                self.assertEqual(restore(packet),(seq,j))
                _,x=reduced([v for v in seq if v is not None])
                z=list(errors(x,j))
                self.assertEqual(costs,[direct(z[i:i+64],16) for i in range(0,len(z),64)])
                with self.assertRaises(ValueError):
                    restore(packet+b"\x00")
                with self.assertRaises(ValueError):
                    restore(packet[:-1])
        self.assertEqual(parameter([2]*64),(192,0))

    def test_pilot_never_inspects_the_rest(self):
        def values():
            for i in range(96):
                yield None
                yield (5*i)%137
            raise AssertionError("read an unpurchased sample")
        s=chart(values())
        self.assertEqual(len(descriptors(schedule(s))),len(s["programs"]))

    def test_order_at_every_small_tick(self):
        rng=Random(62584)
        for _ in range(8):
            x=[rng.randint(-60,60) for _ in range(96)]
            s=chart(x,64)
            for group,table in zip(s["ranges"],endpoints(reduced(x)[1]),strict=True):
                full=[]
                for end,i,j in group:
                    full.extend(repeat([s["programs"][i],s["programs"][j]],end+1-len(full)))
                expected=[sorted(ORDER,key=lambda j:(128-k)*table[j][0]+k*table[j][1])[:2]
                          for k in range(129)]
                self.assertEqual(expected,full)
        self.assertEqual(list(sweep([(2,2)]*32,32768)),[(65536,0,1)])
