"""Two input sites determine the marked channel after 2p weighted updates.

One public prime p > 38. At each step the leftmost vector must have exactly
one active coordinate with amplitude in {-2,-1,1,2}. All arithmetic is
integral. The two-read program assumes the full signal contract.
"""
from dataclasses import dataclass

from algofoundry.endpoint import prime
from algofoundry.routed import Decoder,additive,checked,conflict,require

AMPLITUDES=(-2,-1,1,2)


def book(p,scales):
    """Allowed symbol sets of independently placed signals with the listed factors."""
    return additive([{v*a for a in AMPLITUDES} for v in scales],p)


@dataclass(frozen=True)
class Filter:
    period: int
    taps: tuple
    decoder: Decoder

    def measure(self,read):
        value=None
        for i,u in self.taps:
            z=read(i)
            if value is None:
                value=[0]*len(z)
            require(len(value)==len(z)>=3 and all(type(v) is int for v in z),"expected integer vectors")
            for j,v in enumerate(z):
                value[j]+=u*v
        return tuple(x%self.period for x in value)

    def select(self,read):
        return self.decoder.select(self.measure(read))


def prepare(p,policy):
    """Known evolution. Compile the formula at the specified prime."""
    require(prime(p) and p>38,"prime must exceed 38")
    decoder=checked(policy,book(p,(1,-4,-14)))
    return Filter(p,((2*p-2,-9),(2*p,1)),decoder)


def omit_origin(original,terminal,earlier,policy):
    """Try deleting site zero from a purchased two-response program.

    Return None on an inapplicable or ambiguous deletion. A failed policy
    certificate remains an error. Both response rows must be available.
    """
    original.check(terminal,earlier)
    if original.time<=0 or original.taps[0][0]!=0:
        return None
    p=original.period
    _,weight=original.taps[0]
    table=book(p,(original.scale,1,-weight))
    if conflict(table) is not None:
        return None
    return Filter(p,original.taps[1:],checked(policy,table))


def replay_medium(p):
    """A second family in which an omitted training comparison matters."""
    require(prime(p) and p>=29,"prime must be at least 29")
    s=pow(5,-1,p)
    return 2,(s-2)%p,((3*s-4)*pow(2,-1,p))%p


def forward(t,medium=(2,2,9)):
    """Reference coefficients of the physical boundary in the initial state."""
    require(type(t) is int and t>=0,"nonnegative step")
    a,b,c=medium
    require(all(type(x) is int for x in medium),"integer coefficients")
    v=(1,)
    for _ in range(t):
        x=v+(0,0,0)
        v=tuple(x[j-1]+(b if j%2 else a)*x[j]+c*x[j+1] for j in range(len(v)+1))
    return v


def discover(p,selector,decoder,medium=(2,2,9)):
    """Run the earlier learned search with a single calibration and try a deletion."""
    from algofoundry.response_search import search
    require(prime(p) and 29<=p<=127,"unsupported search prime")
    terminal=forward(2*p,medium)
    seen={}
    def inspect(t):
        require(not seen,"extra purchase")
        seen[t]=forward(t,medium)
        return seen[t]
    old,history=search(terminal,inspect,selector,budget=1,cap=max(p,59))
    candidate=omit_origin(old,terminal,seen.get(old.time),decoder)
    return old,candidate,history


if __name__=="__main__":
    import json
    from pathlib import Path
    p=43
    search_policy=json.loads(Path("model/response.json").read_bytes())
    local_policy=json.loads(Path("model/routed.json").read_bytes())
    old,new,history=discover(p,search_policy,local_policy)
    require(history==[(43,(3,43,32),3)] and old.taps==((0,18),(84,13),(86,32)),
            "different learned calibration")
    require(new is not None and new.taps==((84,13),(86,32)),"no certified improvement")
    print("Calibration",history[0][0])
    print("Original taps",old.taps)
    print("Certified new taps",new.taps)
    print("Scale-normalized taps",prepare(p,local_policy).taps)
