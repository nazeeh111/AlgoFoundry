"""Find a certified program with at most seven verifier calls.

For n>=4, every nonempty subset must have a private nonquiet symbol,
and the entire instrument must be solvable. The verifier must accept a
candidate exactly when all its nonquiet comparisons through four events
are strict. Otherwise it returns any one true failing difference.
See docs/quiet-game.md for the information model and precise guarantees.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType
import json
import zlib

from algofoundry.routed import require
from algofoundry.routed_quiet import Rule

EXPECTED = "dbcf45dca98375761477faff7eeeaa8b0f417413c47adaeeabee078039a112d6"


@dataclass(frozen=True)
class Decision:
    rule: Rule | None
    history: tuple

    @property
    def solved(self):
        return self.rule is not None


@dataclass(frozen=True)
class Controller:
    menu: tuple
    masks: object
    policy: object

    def search(self, verify):
        """Success includes the paid acceptance. None as the rule proves
        that the six-coefficient library is insufficient for this task.
        """
        state = (1<<len(self.menu))-1
        history = []
        for _ in range(7):
            bound,w = self.policy[state]
            reply = verify(w)
            if reply is None:
                terms = tuple((i//2+1,1-i%2,c) for i,c in enumerate(w) if c)
                return Decision(Rule(terms,2),(*history,(w,None)))
            d = tuple(reply)
            require(len(d)==6 and all(type(x) is int and -1<=x<=1 for x in d)
                    and sum(x*y for x,y in zip(w,d,strict=True))<=0,"invalid reply")
            history.append((w,d))
            code = 0
            for x in d:
                code = 3*code+x+1
            state &= self.masks.get(code,0)
            if not state:
                return Decision(None,tuple(history))
            require(self.policy[state][0]<bound,"no budget reduction")
        raise ArithmeticError("policy did not terminate")


def load(tie="trained",path="model/quiet-game.zlib"):
    dec = zlib.decompressobj()
    raw = dec.decompress(Path(path).read_bytes(),250000)
    require(dec.eof and not dec.unused_data and not dec.unconsumed_tail and
            sha256(raw).hexdigest()==EXPECTED,"unexpected game")
    data = json.loads(raw)
    require(tie in data["policies"],"unknown tie rule")
    masks = {d:int(m,16) for d,m in data["replies"]}
    policy = {int(s,16):(n,tuple(w)) for s,n,w in data["policies"][tie]}
    return Controller(tuple(map(tuple,data["menu"])), MappingProxyType(masks),MappingProxyType(policy))


if __name__=="__main__":
    from algofoundry.quiet_rank import dot
    from bench.quiet_targets import directions

    targets = directions(dict(key=("example",5,0),groups=[(2,6,7),(8,11)],silent=0))
    result = load().search(lambda w: next((d for d in targets if dot(w,d)<=0),None))
    for proposal,reply in result.history:
        print(proposal,"accepted" if reply is None else reply)
    require(result.solved,"expected a solution")
