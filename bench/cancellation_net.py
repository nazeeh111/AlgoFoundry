"""A small frozen neural comparator trained on the same successful pulses.

One deterministic batch optimizer, no third-party dependencies. The
network is antisymmetric under simultaneous reversal of the field and
exchange of settings. No held-out settings enter optimization.
"""
from argparse import ArgumentParser
from hashlib import sha256
from math import log, sqrt
from pathlib import Path
import json

HIDDEN = 12
STEPS = 960
UNIT = 1000000


def features(n, i, p, q):
    return ((n-2*i-1)/(n+1), (q-p)/(p+q))


def fit():
    data = Path("results/cancellation/training.json").read_bytes()
    src = json.loads(data)["growing"]["history"]
    examples = []
    for _, x, t, _ in src:
        a, b, yes = t[-1]
        if yes != 1:
            raise ValueError("a calibration failed")
        examples.append((*features(*x), log(a/b)))
    params = [int.from_bytes(sha256(f"field-{i}".encode()).digest()[:3], "big")/2**23-1
              for i in range(3*HIDDEN)]
    m = [0.]*len(params)
    v = [0.]*len(params)
    stages = []
    for step in range(1, STEPS+1):
        gradient = [0.]*len(params)
        loss = 0.
        for x, y, goal in examples:
            out = 0.
            units = []
            for j in range(0, len(params), 3):
                a = params[j]*x+params[j+1]*y
                # Odd smooth activation with growing slope.
                root = sqrt(1+a*a)
                units.append((a*root, (1+2*a*a)/root))
                out += units[-1][0]*params[j+2]
            error = out-goal
            loss += error*error
            for k, (activation, derivative) in enumerate(units):
                j = 3*k
                g = error*params[j+2]*derivative
                gradient[j] += g*x
                gradient[j+1] += g*y
                gradient[j+2] += error*activation
        if step in (1, 8, 32, 128, 512, STEPS):
            stages.append([step, round(loss/len(examples)*10**9)])
        for j, g in enumerate(gradient):
            m[j] = 0.9*m[j]+0.1*g
            v[j] = 0.999*v[j]+0.001*g*g
            lr = 0.02 if step <= 600 else 0.004
            params[j] -= lr*(m[j]/(1-0.9**step))/(sqrt(v[j]/(1-0.999**step))+1e-8)
    return dict(activation="x_sqrt_1_plus_x2", unit=UNIT,
                weights=[round(x*UNIT) for x in params], examples=len(examples),
                training=sha256(data).hexdigest(), mse_times_1e9_before_update=stages)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--init", action="store_true")
    args = p.parse_args()
    net = fit()
    print(net["mse_times_1e9_before_update"])
    file = Path("model/cancellation-net.json")
    if args.init:
        with file.open("x") as out:
            json.dump(net, out, sort_keys=True, separators=(",", ":"))
            out.write("\n")
    if json.loads(file.read_bytes()) != net:
        raise ValueError("neural fit does not match")


if __name__ == "__main__":
    main()
