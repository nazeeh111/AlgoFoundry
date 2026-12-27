"""One deterministic, price-free coordinate sweep after the first failure."""
from fractions import Fraction as F
from .two_attempts import require


def middle(rows):
    """Both endpoints of the interval minimizing a weighted absolute sum."""
    total = sum(w for _,w in rows)
    require(total>0 and all(w>0 for _,w in rows),"no varying observations")
    def select(order):
        seen = 0
        for x,w in order:
            seen += w
            if 2*seen>=total:
                return x
        raise ValueError("missing median")
    ordered = sorted(rows)
    return select(ordered),select(reversed(ordered))


def repair(spec,gain,coords):
    """Visit free coordinates in their original input order once.

    This routine has no success threshold, incumbent cost or information
    about an alternative proposal. A plateau contains a continuum of
    minimizers. Project onto it and round to nearest, even at ties.
    """
    z = list(coords)
    row = list(spec.construct(z,gain))
    trace = []
    for j,col in enumerate(spec.columns):
        lines = [(F(z[j])-F(x,a),w*abs(a))
                 for x,a,w in zip(row,col,spec.weights,strict=True) if a]
        lo,hi = middle(lines)
        value = round(min(hi,max(lo,F(z[j]))))
        row = [x+(value-z[j])*a for x,a in zip(row,col,strict=True)]
        z[j] = value
        trace.append([str(lo),str(hi)])
    return z,trace
