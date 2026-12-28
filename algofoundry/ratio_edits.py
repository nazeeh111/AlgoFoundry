"""Effect of restoring a subset of the exact adjacent binomial ratios."""
from fractions import Fraction
from math import comb, lcm

from algofoundry.ratio_budget import check, indicator, influence, positive, witness


def restore(row, positions):
    """Return positive integer weights up to scale, preserving all unedited ratios.

    This operation is diagnostic. It assumes access to the correct ratios.
    For an actual row check indicator() again after the edit.
    """
    n = len(row)-1
    active = frozenset(positions)
    check(n >= 1 and all(type(x) in (int, Fraction) and x > 0 for x in row),
          "positive rational weights required")
    check(all(type(i) is int and 0 <= i < n for i in active), "invalid positions")
    out = [Fraction(1)]
    for i in range(n):
        slope = (Fraction(n-i, i+1) if i in active else Fraction(row[i+1], row[i]))
        out.append(out[-1]*slope)
    scale = lcm(*(x.denominator for x in out))
    return tuple(int(scale*x) for x in out)


def one_edit(n, delta):
    """Worst normalized leakage after one correction, over all input rows
    with normalized leakage at most delta. For n >= 5 and 0 <= delta < 1.
    Compare H times this bound with one for a uniform safety certificate.
    """
    check(positive(n) and n >= 5 and type(delta) in (int, Fraction) and 0 <= delta < 1,
          "need order at least five and a rational leakage in [0,1)")
    m = 2*n//3
    d = Fraction(delta)
    return d*(1+(influence(n)[m]-d*influence(n-1)[m])/(n-(n-m)*d))


def extremal(n, delta):
    """Return the original row and an edit index attaining one_edit()."""
    one_edit(n, delta)
    a, b = delta.numerator, delta.denominator
    return tuple(b*comb(n, i)-a*comb(n-1, i) for i in range(n+1)), 2*n//3


def infinitesimal(n):
    """Largest first-order amplification, allowing any subset of edits."""
    check(positive(n), "positive order required")
    return Fraction(2*n+3**n-1, 4*n)


def example(n, delta, H):
    """A single concrete pair of local traces for the edited row."""
    row, position = extremal(n, delta)
    edited = restore(row, [position])
    after = indicator(edited, H)
    check(after == H*one_edit(n, delta), "example differs from bound")
    rival, target = witness(edited, H)
    return dict(position=position, before=str(indicator(row, H)), after=str(after),
                certified_before=H*delta < 1, certified_after=after < 1,
                rival=rival, target=target)


if __name__ == "__main__":
    from argparse import ArgumentParser
    from json import dumps
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int)
    parser.add_argument("delta", type=Fraction, help="normalized leakage before the edit")
    parser.add_argument("--amplitude", type=int, default=2)
    args = parser.parse_args()
    print(dumps(example(args.n, args.delta, args.amplitude), indent=2))
