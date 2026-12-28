# How one exact correction can break a cancellation test

At order eight, a row of positive weights can select the right sensor
on every allowed input. Replace just its sixth adjacent ratio by the
correct value and a silent sensor can outrank the responsive one by
a factor of **2.58**. The calculation uses exact rational arithmetic
throughout. A correction can break the cancellation between two errors.

This is a mathematical follow-up to the [frozen sensor trial](reduction-results.md).
We inspected those results before designing this study. All new
counterexamples and corrections are diagnostic. They had no role in
training or scoring the earlier models.

[Planner](../algofoundry/ratio_budget.py) ·
[Corrections](../algofoundry/ratio_edits.py) ·
[Exact results](../results/ratios/study.json) ·
[Independent replay](../verification/ratio_study.py)

## Try the failure

From a checkout with Python 3.12 run

```sh
python3 -B -m algofoundry.ratio_edits 8 1/100
```

The input row is $\widehat w_i=\binom{8}{i}-\binom{7}{i}/100$ up to
scale. The original error changes smoothly from one end to the other.
Its leakage is $1/100$. The program restores the ratio at index 5
between coefficients 5 and 6 and leaves all other ratios unchanged.
It prints two signed traces. Scoring the traces with the edited row
gives the rival $51388/19925$ times the target. The exact binomial row
gives zero for the rival and one for the target. Restoring **all**
ratios gives the correct choice again.

## What the certificate measures

At every order from zero through $n$, one sensor alone responds.
The magnitude is between one and $H$. The sensor and sign may change
at every order. Its order-$j$ response vector is $y_j$. We observe local
changes $z_i$, the order-$i$ forward differences of this sequence at
zero. The exact score vector at order $n$ is therefore
$\sum_i \binom ni z_i=y_n$. This is the response law of the
[sparse instrument](calibrated-layouts.md).

For an approximate row, expand
$\sum_i \widehat w_i(x-1)^i=\sum_j c_j x^j$. The actual score is
$\sum_j c_j y_j$. The function `indicator(row, H)` returns

$$
 H\frac{\sum_{j<n}|c_j|}{c_n}.
$$

It measures the largest rival contribution relative to a **unit final
signal in isolation**. Earlier signals can also weaken the target.
A value strictly below one guarantees a unique correct choice on
every allowed panel. Each earlier signal can narrow the absolute
score gap by at most $H|c_j|$. At or above one, `witness(row, H)`
puts all earlier signals on a single rival with signs that make
their contributions add. Ties count as loss of the guarantee.

This model studies weight errors with exact sums. It makes no claim
about independent noise on the traces, rounding during summation,
multiple simultaneous responses or arbitrary real data.

## Planning for independent errors

Suppose each allowed ratio can vary independently by a factor between
$1/(1+\eta)$ and $1+\eta$. Set $W_0=1$ and
$W_i=2^i\binom ni-W_{i-1}$ for $1\le i<n$.
If at most $s$ ratios are wrong, the sharp threshold is
$1/(H M_s)$, where $M_s$ is the sum of the $s$ largest $W_i$.
Those indices form a consecutive band. Start with the smaller
forward factor at the right end and alternate leftwards to attain
a tie at the threshold.

```sh
python3 -B -m algofoundry.ratio_budget 32 --errors 1 --eta 1/1000000
python3 -B -m algofoundry.ratio_budget 8 --protect 2
```

The first example uses $H=2$. Even a single uncertain ratio at index
21 needs $\eta<1/280130920382462$. With errors allowed at every
unprotected position and $\eta=10^{-6}$, the optimal plan protects
indices 4 through 31. The second example requires exact ratios at
4 and 5. Elsewhere it tolerates $\eta<1/2976$. Intervals in the
interface include the left endpoint and exclude the right one.

Use `plan.safe(Fraction(...))` for exact decisions. A displayed decimal
is rounded. The full sequence of plans takes linearly many integer
operations on integers whose bit lengths grow with $n$. The two-
endpoint test in `fixed_safe` also supports a prescribed set of
uncertain positions.

Choosing what to protect in advance and choosing what to correct in
one measured row are different problems. Restricting the set of
allowed errors can only help a worst-case guarantee over that set.
Changing a particular error can worsen the actual row.

## What happened in the trained models?

We replayed the first sensor choice at each distinct pair of sparse
task and pool size on the paid path. This keeps the underlying queries
fixed. All methods are charged for unsuccessful controls as well.

| Order | Pairs | First checkpoint | Neural | Neural rounded | Final program |
|---:|---:|---:|---:|---:|---:|
| 2–4 | 43 | 17 | 43 | 43 | 43 |
| 5 | 24 | 3 | 19 | 24 | 24 |
| 6 | 37 | 15 | 11 | 37 | 37 |
| 7–10 | 121 | 23 | 17 | 18 | 121 |
| **All** | **225** | **58** | **90** | **122** | **225** |

The final rule is the classical binomial recurrence. A rescaled first
checkpoint makes the same choices. These results provide no evidence
that the final program exceeds that baseline.

For orders 1 through 32 the neural row passed the universal certificate
only through order 4. The rounded neural row passed through order 6.
Giving the rounded row the exact **last** ratio extended the guarantee
through 11. At 12 the corrected indicator was already above 1,222.
This is a retrospective intervention with access to an exact answer.

At each order through 10 we tried every subset of corrected ratios in
both neural variants. Among 4,092 subsets and 18,434 directed edges
that add one correction, seven edges went from certified to uncertified.
All seven were in the unrounded row at order 8. For instance,
correcting indices 5, 6 and 7 gave an indicator of 0.9663. Adding
index 2 raised it to 1.1716. The indicator is a universal test. Losing
the guarantee does not imply failure on every particular input.

## A concrete sensor failure

The [audit](../bench/ratio_study.py) takes the exact order-five neural
weights and constructs a pair of extremal local traces. They start
with $(-2,4,-8,16,-32,62)$ and $(0,0,0,0,0,1)$. At the sixth order
the second sensor again receives a unit response. Four more traces
are zero. The neural prediction favors width 3 over width 5 by a factor
of 2.3534 at order five. In the actual instrument only width 5 responds
when the probe misses both marks.

On the separate eight-axis example, axes 6 and 7 are marked. The
unrounded method returns a verified fallback costing 2,147,452,785
entries. Both the exact and rounded rules reach the optimum of
1,073,741,824. The independent check constructs row lengths, sums the
rows sampled by each sensor, enumerates all 256 binary masks and
replays the complete searches. The constant tail is counted by length.
These are simulated arrays. No billion-entry allocation is needed.

## Can we safely install the corrections one at a time?

There are two ways to ask this question. One has to tolerate **every**
subset. The other gets to choose an order and must tolerate **each
intermediate row** in that order. Both tests include the original row.
The leakage $E$ is the indicator divided by $H$.

```sh
python3 -B -m algofoundry.ratio_subsets 8
python3 -B -m algofoundry.ratio_schedule 8 1/100 --optimize
```

* **Arbitrary subsets.** At order eight with $H=2$ the sharp threshold
  for initial leakage is about 0.002432. The first command brackets it
  with exact rationals. Below the threshold all corrections are safe
  on every row with at most that initial leakage. The first failure
  can be realized by the smooth row above with corresponding initial
  leakage and edits at positions 0, 2, 4 and 6. The [implementation](../algofoundry/ratio_subsets.py)
  evaluates the extremal formula only on its proved interval.
* **Choosing an order.** For the example with initial leakage 0.01,
  the increasing order peaks at $53/80$. Even the best sequence peaks
  at $515/797$. Both are above the limit $1/2$. Every possible order
  therefore has an intermediate row for which some input can fail.
  The input witnessing a failure may depend on the order.
* **Scaling up.** The [schedule calculator](../algofoundry/ratio_schedule.py)
  computes the exact worst peak for a left-to-right update with a
  linear number of integer operations. This order is asymptotically
  optimal in the worst case. The optional search on one particular
  row visits every subset and is limited to 16 ratios.

If intermediate states must be used, certify each one. Where possible,
assemble the full exact row first and switch to it in one operation.

The [subset check](../verification/ratio_subsets.py) independently
examines 134,168 finite edits and brackets 27 thresholds through order
128. The [schedule check](../verification/ratio_schedule.py) tests
5,200 combinations of a column and a state, then checks small optimal
paths by trying to reach the completed row under a strictly better cap.

## Reproduce

```sh
sh tools/check-ratios.sh
```

The suite checks all small error supports and endpoint choices through
order nine at $H=1,2$, 49,004 finite single edits, 18,434 columns of
linearized edit maps, and the model and physical examples above. The
columns and the edges are different counts that happen to agree.
[The check for the original registered trial](reduction-results.md)
also verifies the seed, the one-shot journal and all 17 methods.
