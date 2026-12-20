"""Frozen discrete inference from the 26-logit model."""
from math import isfinite
from .selector import WIDTHS, OPERATIONS, classify

ARITIES = WIDTHS+(6,)


def decode(logits):
    if tuple(map(len,logits))!=ARITIES:
        raise ValueError("bad parameter layout")
    if not all(type(x) in (float,int) and isfinite(x) for row in logits for x in row):
        raise ValueError("non-finite parameter")
    return tuple(row.index(max(row)) for row in logits)


def fold(values,op):
    if not values:
        raise ValueError("empty query")
    z=values[0]
    for x in values[1:]:
        z=OPERATIONS[op][z+x]
    return z


def predict(prepared,model):
    code = decode(model["logits"])
    if list(code)!=model["code"]:
        raise ValueError("decoder mismatch")
    return fold(classify(prepared,code[:7]),code[-1])
