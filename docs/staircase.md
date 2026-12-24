# Eleven possible minimum depths, one fixed problem

At 281,474,976,713,251 observations, consider **every** real noise
allowance from 0.9996% to 1% excess. The only possible minimum
fractional depths are

$$
 102,\ 105,\ 106,\ 108,\ 109,\ 110,\ 111,\ 116,\ 118,\ 119,\ 121 .
$$

Each is attained. For example, no choice of tolerance in this interval
makes 112 through 115 necessary. The bit lab checks the result from
a [756-byte certificate](../results/staircase.json). This is a
retrospective extension of the [two-endpoint calculation](sensitivity.md).
The proof concerns the minimum depth, not the choice of a unique
filter. The exceptionally high degree also makes the absolute noise
gain extremely large.

## Reduction to one row

Use the [integer coordinates](missing-algorithm.md) v and w. At
depth 120, set $x=-4722366482826175447040$. The [independent
reader](../verification/staircase.py) bounds the **true minimum over
real w** at $x-1,x,x+1$. It uses separate lower and upper bounds for
the full absolute norm from the [polynomial objective](compressed-objective.md)
with p = 72. The two outer rows have excess greater than 1%, while
the middle one has excess strictly below 1%. This is enough to
localize all possible designs at depths up to 120.

Indeed, partial minimization of a jointly convex function preserves
convexity. The outer values exclude the two rays beyond them. Any
dyadic formula at a smaller depth can be scaled to depth 120 by
doubling both coefficients. Its first coordinate after scaling
would have to equal x. The corresponding first coordinate at each
depth $a=101,\ldots,120$ is $x/2^{120-a}$, an integer.

Fix that first coordinate. At each of the 20 depths the reader
bounds the price of a proposed second coordinate w and both immediate
integer neighbors. The upper bound at w is strictly lower than both
neighboring lower bounds. By convexity in the second variable this
certifies the unique cheapest integer on that row. At 101 even that
minimum exceeds 1%. At 121 an explicit formula passes the tightest
test. The latter witness suffices and need not minimize cost at 121.

When the new pair is twice its predecessor, the normalized filter
is identical and the extra bit can never be necessary. Every other
new optimum has an upper price below the preceding lower price,
and there is a verified allowance strictly separating them. These
are all possibilities. The argument proves the **set** of minima
exactly even though the critical real allowances have only been
enclosed. It applies whenever one first-coordinate row contains
every solution at the largest tested gain and is divisible at the
smaller depths.

| Allowed excess | Minimum bits |
|---:|---:|
| 1% | 102 |
| 0.999954% | 105 |
| 0.999952% | 106 |
| 0.99995105% | 108 |
| 0.99995103% | 109 |
| 0.9999510212% | 110 |
| 0.99995102% | 111 |
| 0.999951018127% | 116 |
| 0.9999510181265% | 118 |
| 0.99995101812643% | 119 |
| 0.9996% | 121 |

The example allowances are representative values inside their
certified ranges. The [full result](../results/staircase-verified.json)
encodes outward bounds on the relative excess in units of $10^{-22}$
before conversion to a percentage. Their width is at most two units
in every recorded price. Entering a custom allowance inside an
unresolved boundary interval yields an explicit uncertainty message.
The slider spacing is by successive possible depths, not a linear
noise scale.

## Reproduce

```sh
python3 -m algofoundry.staircase --out build/staircase.json
cmp results/staircase.json build/staircase.json
python3 -I verification/staircase.py --input build/staircase.json --out build/staircase-verified.json
cmp results/staircase-verified.json build/staircase-verified.json
node tests/contrast.cjs
```

The Python designer uses discrete polynomial primitives. The
checker uses rational sums of falling factorials and signed dual
inequalities. The [browser implementation](../demo/width/contrast.js)
evaluates the factorial sums backwards using BigInt. It reads
only the original short certificate. It neither fetches nor reads
the table of transitions. Node checks every output field against
Python, including both neighbors on each row. The generation run
took 5.84 process seconds, independent reading 7.74. This work
reuses the earlier problem and two witnesses. No new model evaluation
or general frequency claim is implied.
