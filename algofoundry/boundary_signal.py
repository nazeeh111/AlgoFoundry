"""An integer boundary time series can sometimes be read at two initial sites.

One channel at each time has a nonzero amplitude in [-H,H]. This promise
is on the boundary values. Initial interior values can be much larger.
"""
from math import comb

from algofoundry.endpoint import distance, prime
from algofoundry.response_search import require


def lucas(n):
    require(type(n) is int and n >= 0, "nonnegative index")
    a, b = 2, 1
    for _ in range(n):
        a, b = b, a+b
    return a


def row(n):
    """Contribution of every initial site to the boundary value at time n."""
    require(type(n) is int and n >= 0, "nonnegative time")
    return tuple(comb(2*n, n-i)-(comb(2*n, n-i-1) if i<n else 0) for i in range(n+1))


def prepare(k, p, H=2):
    """Compile a two-site decision for n=(kp+1)/2. Only a sufficient range."""
    require(type(H) is int and H>=2 and prime(k) and k>H and prime(p), "invalid problem")
    require(k <= 2*p.bit_length()+2 and p > H*lucas(k), "outside sufficient range")
    n, u = (k*p+1)//2, pow(k,-1,p)

    def choose(read):
        a, b = read(n), read(n-2)
        require(len(a)==len(b)>=2 and all(type(x) is int for r in (a,b) for x in r),
                "expected two integer vectors")
        scores = [distance(u*(x-y), p) for x,y in zip(a,b,strict=True)]
        high = max(scores)
        require(high and scores.count(high)==1, "inconsistent with boundary promise")
        return scores.index(high)
    return n, choose


if __name__ == "__main__":
    from argparse import ArgumentParser
    import json
    from pathlib import Path
    from algofoundry.response_search import search

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("order", type=int)
    parser.add_argument("--budget", type=int, default=1)
    args = parser.parse_args()
    model = json.loads(Path("model/response.json").read_bytes())
    plan, log = search(row(args.order), row, model, args.budget)
    print("purchases (time, best proposal, current reads)", log)
    print("program", plan)
