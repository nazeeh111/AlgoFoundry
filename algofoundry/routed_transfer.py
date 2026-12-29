"""One comparison from the previous weights, using only the current task block.

A tied teacher or a graph without exactly two sinks gives no advice.
A strict proposal must fit together with every current constraint.
No universal graph is used here.
"""
from dataclasses import dataclass
from algofoundry.routed import features,require,weights


@dataclass(frozen=True)
class Advice:
    sinks: tuple
    preference: tuple


def unresolved(current,mask,teacher):
    """Compare the two observed sink signatures under the old scoring rule."""
    require(type(mask) is int and 0<mask<256,"nonempty mask")
    w=weights(teacher)
    winners=set()
    others=set()
    for x,y in current:
        require(type(x) is int and type(y) is int and 0<x<256 and 0<y<256,"bad signature")
        winners.add(x&mask)
        others.add(y&mask)
    require(bool(others) and bool(winners),"missing observations")
    pair=tuple(sorted(others-winners))
    if len(pair)!=2:
        return Advice(pair,())
    def value(x):
        return sum(a*b for a,b in zip(w,features(x),strict=True))
    a,b=pair
    margin=value(a)-value(b)
    return Advice(pair,() if not margin else (a,b) if margin>0 else (b,a))
