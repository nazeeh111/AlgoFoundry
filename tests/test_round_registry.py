"""Verify all-mode inputs, charge true work and reject inconsistent prior records."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory

from algofoundry.round_controls import DIRECT,raw_chart
from algofoundry.round_trial import attempt,validate_program,bounds_record
from algofoundry.round_space import Request,exchange
from algofoundry.rounding import frame,proposal
from algofoundry.round_joint import conditional_last,adjugate,protect
from algofoundry.scan_search import read
from bench import round_agents
from verification import round_replay as verify
from algofoundry.round_exact import certificate,threshold,polytope


class Controls(TestCase):
    def test_registry_keys(self):
        program=read("results/round-pilots/short.json")
        actual={f.name:sha256(f.read_bytes()).hexdigest() for f in Path("results/round-source").glob("*-*.json")
                if int(f.stem.split("-")[-1])<24}
        validate_program(program,actual)
        actual["0-0000.json"]="0"*64
        with self.assertRaises(ValueError):
            validate_program(program,actual)

    def test_independent_trajectory(self):
        cases=[Request("change",2,3,2),Request("missing",3,3,1),Request("missing",3,3,2),
               Request("derivative",5,3,noise=(3,2,3,2,5,4,3,4,3),tolerance="1/125")]
        for spec in cases:
            opt=exchange(spec)
            g=polytope(opt)
            c=certificate(opt,g,threshold(g))
            verify.verify(c)
            f=frame(opt)
            C=1<<c["bits"]
            m=verify.chart(c)
            for rule in verify.FIXED:
                answer=proposal(opt,f,C,rule)
                verify.audit_attempt(answer,c,m,rule,{})
                if rule in ("smallest","first","tournament"):
                    modified=protect(opt,f,C,rule)
                    verify.audit_attempt(modified,c,m,"defer-"+rule,{})
                if rule in ("smallest","tournament"):
                    raw=raw_chart(opt,f,C,rule)
                    verify.audit_attempt(dict(raw,raw=list(raw["raw"])),c,m,"raw-"+rule,{})
            for name in DIRECT:
                answer=attempt(opt,f,C,name)
                verify.audit_attempt(answer,c,m,name,{})
            answer["cost"]+=1
            with self.assertRaises(ValueError):
                verify.audit_attempt(answer,c,m,name,{})

    def test_last_calculation(self):
        spec=Request("derivative",5,3,noise=(3,2,3,2,5,4,3,4,3),tolerance="1/125")
        f=frame(exchange(spec)).at_gain(512)
        prec=adjugate(f.cov)
        self.assertEqual(f.rounded(),(-256,-365,-73))
        self.assertEqual(conditional_last(f,prec),(-256,-366,-73))
        for j in range(3):
            _,rest=f.take(j)
            self.assertEqual(rest.rounded(),tuple(f.rounded()[i] for i in rest.labels))
            reverse=[]
            for t in range(2):
                _,last=rest.take(1-t)
                reverse.append(last.rounded()[0])
            self.assertEqual(tuple(reverse),conditional_last(rest,prec))

    def test_charge_and_cache(self):
        original=Request("change",3,3,2)
        # Warm every input cached property on the caller.
        frame(exchange(original))
        counts=[]
        seen=[]
        tested=Request.test
        def check_signal(spec,*args):
            counts.append(spec)
            return tested(spec,*args)
        def ensure_fresh(spec):
            self.assertEqual(set(spec.__dict__),set(asdict(spec)))
            seen.append(spec)
            return exchange(spec)
        for label in ("quadratic","tournament","corner"):
            counts.clear()
            with patch.object(Request,"test",check_signal),patch.object(round_agents,"exchange",ensure_fresh), \
                 patch.object(round_agents,"frame",wraps=frame) as calls:
                result,timing=round_agents.fresh(original,label,{"quadratic":"quadratic","tournament":"tournament"})
            self.assertEqual(result["status"],"success")
            self.assertEqual(calls.call_count,int(label=="tournament"))
            self.assertEqual(len(counts),2*len(result["proposals"])+result["work"]["terminal"])
            self.assertTrue(all(x is seen[-1] for x in counts))
            self.assertGreaterEqual(timing["cpu"],timing["continuation_cpu"])
        self.assertEqual(len({id(q) for q in seen}),len(seen))

    def test_changed_model(self):
        root=Path("results")
        files,records=bounds_record(root)
        manifest=dict(files=files,records=records)
        round_agents.validate_panel(root,manifest)
        for key in ("model/round-joint.json","model/section.json"):
            # Substitute an actual different file for hashing in the secondary run.
            # Leave the recorded panel and both release snapshots untouched.
            with TemporaryDirectory() as td:
                different=Path(td)/"copy"
                different.write_bytes(Path(key).read_bytes()+b" ")
                with patch("algofoundry.round_trial.identity",
                           side_effect=lambda p:sha256((different if str(p)==key else p).read_bytes()).hexdigest()):
                    with self.assertRaisesRegex(ValueError,"stale policy"):
                        round_agents.validate_panel(root,manifest)
