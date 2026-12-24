# How much precision can feedback save?

On 290 polynomial reconstruction and differentiation tasks, a cubic
elimination procedure reduced a **sufficient** bit depth on every
grid relative to the elementary triangle bound. When both procedures
use the same translation rule and check every corner of the joint
error cube, greedy feedback saves bits over direct rounding on
**200 grids**, ties on **87** and costs more on **three**. This
retrospective comparison measures guarantees. The actual minimum
for a filter can be much lower. The [plan](precision-envelope-plan.md) records what was
already exposed.

## A practical rule

For each remaining coordinate and sample pair, compute the correction
that fixes the coordinate, can move that sample and leaves the other
remaining samples unchanged. Subtract its predicted cost from the
cost of changing just that coordinate. Choose the largest saving,
breaking ties in favor of cheaper corrections. An inverse update
removes the chosen row and column. Once all corrections are fixed,
apply the prescribed translation and round exactly once at each
coordinate. The [derivation](precision-envelope.md) proves the
guarantee and distinguishes the cubic and exponential algorithms.

```sh
python3 -m algofoundry.recover --degree 4 --samples 10 --missing 1 \
  --method guaranteed --input 100 94 94 96 100 106 114 124 136 150 \
  --proof build/guaranteed.json
python3 -I verification/envelope.py build/guaranteed.json
```

The observations come from $x^2-5x+100$ with site one hidden.
The filter returns 96 using ten fractional bits. With
`--method minimum` the earlier learned ordering and an exact search
give a nine-bit solution with a proof excluding eight bits. This mode
uses NumPy. Its proof reader is `verification/round_proof.py`.

## Which guarantee is being optimized?

The [records](../results/envelope/) contain 14 methods on each grid.
The [independent audit](../verification/envelope.py) checks 4,060
sufficient gains, 106,048 corners over the four joint tests, the
actual output of every plan and the real and dyadic reference
certificates. It recomputes each optimal interval price using separate
fraction-free elimination for each minor. A predicted depth is the
least nonnegative exponent meeting the indicated test. The sums below
are bookkeeping across grids, with one depth per grid. They do not
measure file size or the integer part of the coefficients.

| Method | Derivative, 20 | Forecast, 30 | Sum, 30 | Change, 105 | Gap, 105 | Total | Mean above true minimum |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exact minimum | 237 | 211 | 64 | 552 | 1230 | 2294 | 0 |
| Direct triangle | 334 | 351 | 194 | 1067 | 1790 | 3736 | 4.97 |
| Every conditional order | 307 | 321 | 160 | 941 | 1679 | 3408 | 3.84 |
| Direct, translated intervals | 301 | 310 | 154 | 912 | 1644 | 3321 | 3.54 |
| Greedy feedback | 283 | 284 | 119 | 788 | 1468 | 2942 | 2.23 |
| Optimal interval feedback | 282 | 281 | 116 | 778 | 1463 | 2920 | 2.16 |
| Direct, zero translation, joint cube | 311 | 322 | 161 | 938 | 1669 | 3401 | 3.82 |
| Direct, translated, joint cube | 286 | 299 | 136 | 857 | 1593 | 3171 | 3.02 |
| Greedy, joint cube | 282 | 277 | 117 | 771 | 1454 | 2901 | 2.09 |
| Interval optimizer, joint cube | 278 | 275 | 114 | 763 | 1435 | 2865 | 1.97 |

The [paired audit](../results/precision-tables.json) also compares
translated greedy feedback to direct rounding **without** translation
under the joint check. The 270 wins and 20 ties in that comparison
combine two changes. At a fixed plan and translation, the joint
test always requires at most as many bits as its enclosing intervals.
For direct rounding with translation the sum falls from 3,321 to 3,171.

Greedy and optimal interval depths coincide on 268 grids. On the other
22 the greedy guarantee costs one more bit. The underlying rational
bounds agree only 24 times. Rounding to a power of two hides much of
the difference. The greedy procedure used the first, cheapest, greatest
saving, greatest relative saving, largest direct cost, and last pivot
priorities in separate runs. Total interval depths in that order were
3,017, 3,208, 2,942, 3,110, 2,952 and 3,131. All variants and paired
outcomes are in the [report](../results/envelope-report.json).

## Checking the larger error set

The interval argument first allows every rounding error between
$-1/2$ and $1/2$, then varies the responses at different sample
sites independently inside their ranges. The joint check removes the
second relaxation. For a given correction plan and translation, write
the possible numerator as $Cx^*+z+HLu$ with u in that error cube
and z now in signal coordinates. Convexity places the maximum weighted
norm at a corner. For fixed displacement, the norm divided by C is
nondecreasing in $1/C$ because the real optimum minimizes the norm at
zero displacement. A Gray-code walk updates one column at each
corner. It raises the running depth only when the current corner
violates the bound. The verifier enumerates all signs in binary order
from the original columns and checks a violating sign vector for each
smaller depth. This extra test costs exponential work in s.

For 55 grids the joint check improves the interval optimizer by one
bit. The greedy plan actually beats the interval optimizer on six
joint tests and loses on 42. For example, [the uniform sum case at
degree eight](../results/envelope/block-08-15-even.json) needs three
bits. Both interval bounds require five bits, while the greedy joint
check requires four and the interval optimizer's joint check still
requires five. Optimality in the interval relaxation does not imply
optimality under joint checking.

## Costs and limitations

Median additional CPU milliseconds in the [recorded runs](../results/envelope-cost/)
are below. The real optimum and the incident rays are shared setup.
The last column is an optional additional calculation on the optimal
interval plan. Raw clocks include elapsed time. These are small exact
Python calculations on a busy host, with no claims of a portable
speed ratio.

| Free coordinates | Real optimum | Rays and inverse | Greedy plan | Optimal plan | Joint check and rounding |
|---:|---:|---:|---:|---:|---:|
| 4 | 1.138 | 1.166 | 0.604 | 0.569 | 0.709 |
| 6 | 1.507 | 1.952 | 1.756 | 4.837 | 1.639 |
| 8 | 2.203 | 3.517 | 4.218 | 73.186 | 4.203 |

Neither interval procedure was usually tight. The optimal bound
attained the true minimum only once and could miss by five bits.
When given the true depth, the greedy plan happened to work on 124
grids and the optimal interval plan on 153. The latter worked on
112 of the 210 new grids, compared with 126 for the deployed learned
ordering. A better guarantee can coexist with worse tight-budget
performance. The proof makes no assumption that a greedy priority
or a trained policy will generalize.
