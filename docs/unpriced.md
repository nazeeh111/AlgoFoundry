# Do these weights need successes or failures?

The [four-rule screen](learned-bounds.md) was trained on the outcomes
of 2,160 proposals. With all prices removed, the same four rules in
the same order can be constructed from the 639 original specifications,
their reference precisions and a different list of 2,160 paths. That
leaves a much smaller role for terminal feedback than the original
training history might suggest.

The question here concerns the second learner that fits proof rules.
The [first learner](correction.md) uses the costs and signs of errors
to generate paths and fit a search policy. These tests give no
price-free replacement for that policy.

## What can be proved without running a fit?

Given exact partial observations $v_i$, compute the six lower and
twelve upper [convex bounds](convex.md) on price. The price is integral
and acceptance means $c_i\le K_i$. Write
$g_{ij}=L_j(v_i)-K_i$ on one side and
$g_{ij}=K_i+1-U_j(v_i)$ on the other. Every positive component
is already a proof of the corresponding decision. The two sides
cannot both have positive components for one feasible example.
A nonnegative mixture cannot decide an example with no positive
component on its side.

Consequently the optimization problem for the best single mixture on
each side can be constructed without any target labels. Put each
example with a positive component on its unique provable side. Drop
every example with no positive component from both fitting problems.
Each dropped example adds one to the total unresolved count, whatever
its true label. The others contribute exactly the strict inequalities
of the original problem on the same side. Their indices stay fixed.
This preserves the actual conflict search, including its deterministic
choice among equivalent solutions. It does change counts in the
training report, since the original report assigned each ambiguous
observation to its true side.

The same reasoning characterizes the best **coverage** of subsets
of pure facets. It leaves room for dependence on exact prices through
the rule for breaking coverage ties. The original fit compared one-sided
errors divided by $\max(1,c_i)$, rounded to millionths. Our
[alternative trainer](../algofoundry/unpriced.py) uses $K_i$ in place
of $c_i$. It compares signed offsets from a common threshold. They
may be negative. Their role is to rank bounds after coverage.

## Two tests

1. Freeze the [path schedule](../results/unpriced-sequence.json)
   and strip the outcomes. Recreate all measurements from scratch.
   Fit three subset sizes and a continuous pair at each of five
   checkpoints. **All 20 coefficient arrays and row orders match**
   the [originals](../results/unpriced/agreement.json). Choosing
   the paths in the first place used feedback. Even the order and
   number of paths can carry information.
2. Withhold the original schedule too. For each problem rank the
   binary paths by a fixed digest of the problem key and path. Take
   three per problem and one more for 243 keys chosen by another
   digest. Fit the rules before opening the earlier schedule or
   models. Both the final two-rule and four-rule fits match the
   historical fit. The six-rule set and the continuous pair differ.
   The two schedules share the same source problems and may overlap.
   This is a retrospective ablation on those problems.

| Training paths | Evaluation paths | Two rules | Four rules | Six rules | Continuous pair | All 18 |
|---|---|---:|---:|---:|---:|---:|
| Historical | Historical | 12 | 3 | 3 | 8 | 3 |
| Balanced | Historical | 12 | 3 | 3 | 13 | 3 |
| Historical | Balanced | 5 | 1 | 1 | 5 | 1 |
| Balanced | Balanced | 5 | 1 | 1 | 3 | 1 |

Table entries count unresolved outcomes out of 2,160 in the indicated
evaluation schedule. The [cross-evaluation](../results/unpriced/cross.json)
retains early exits, proofs of success and proofs of failure separately.
Neither schedule was hidden when we designed these tests. The prospective
[external results](line-results.md) give a separate measure of transfer.

## Reproduce the isolation

```sh
sh tools/check-unpriced.sh independent
sh tools/check-unpriced.sh all
```

The first command creates a fresh temporary directory with the source
modules, one driver, and [the input specifications](../results/correction-inputs.json).
It rejects extra fields, constructs new paths, computes their twelve
measurements and checks that no terminal query or feedback call was
recorded. The parent process compares the output with the [released
weights](../model/screen.json) and [all balanced fits](../results/unpriced/balanced.json)
byte for byte. A [test](../tests/test_unpriced.py) also replaces the
terminal and feedback methods with functions that raise on a call.
The second command adds a replay of all five stages and both directions
of cross-evaluation.

Isolation here means withholding files and excluding the price oracle
from this computation. The geometry alone determines the physical
prices. It would be possible to reconstruct them from the inputs.
The twelve unrounded measurements are themselves expensive numerical
observations. The [timings](../results/unpriced-time.json) include
preparing the geometry once. They exclude finding the reference depths.

## Could different hidden prices have changed the result?

The agreement above holds on one actual price vector. The
[price-interval checker](../verification/price_invariance.py)
addresses a stronger counterfactual. Hold the 2,160 input vectors,
their thresholds and order fixed. Allow each hidden price to range
independently over **every integer** between the two sharp projected
bounds. At the final checkpoint 2,006 intervals are singletons.
The largest contains 3,193 prices. The sum of all interval sizes
is 25,833. No actual price file enters this check.

Coverage does not vary. On one side let $A_i(c)$ and $B_i(c)$
be the rounded one-sided slacks for a coverage-tied competitor and
for the chosen group at price $c$. Each group uses the smallest
slack of its rows. Rounding to nearest with ties to even is monotone,
so the best unrounded row also gives the rounded minimum.
The minimum advantage of the chosen group is exactly

$$
  \min_{c_1,\ldots,c_n}\sum_i(A_i(c_i)-B_i(c_i))
     =\sum_i \min_{c_i}(A_i(c_i)-B_i(c_i)).
$$

Each term depends on only one price, so the minima can be attained
simultaneously. Check zero margins using the actual sparsity and
lexicographic tie-breaks. Readout order depends only on coverage.

**Fourteen of fifteen sparse fits are invariant**, including every
four-rule fit. The final six-rule model is the exception. Its chosen
upper triple has 29 coverage-tied alternatives. One can pull six
units of total rounded slack ahead. The [complete certificate](../results/price-invariance.json)
records the price assignment as deviations from the interval floors.
These are statements for the original price-based trainer, even
though they were established without opening the price log.

### Moving prices while keeping every success

Now anchor at the actual prices and additionally keep the 2,160
success bits fixed. There are 153 prices with another integer option
on the same side of the threshold. For each tied competitor, take the
best possible reduction of its slack disadvantage at each coordinate.
A change to at most $k$ prices can recover no more than the sum of
the $k$ largest reductions, and independent choices attain that sum.

The [search](../bench/price_shift.py) and [separate calculation](../verification/price_shift.py)
find a minimum of **eight price changes** to change the final
six-rule fit. The winning alternative starts eight units behind.
Each of the eight edits removes one unit, then the tie-break selects
the alternative. The [witness](../results/price-shift.json) gives
eight positive sums of absolute values realizing those prices at
the same measurements and respecting even the real lower bounds.
The [reader](../results/price-shift-verified.json) checks all these
properties and the minimum edit count. The lower bound allows the
whole convex price interval. Its matching upper bound works even
with those extra restrictions. This leaves no role for changing a
binary outcome in the construction.

The edits concern independent response curves with the path schedule
fixed. Retraining the original proposer with different prices could
change the schedule. The curves need not arise from one common
instrument. The effect is small enough to be induced by a tie in
the rounded slack, and says nothing by itself about transfer.

Run `sh tools/check-price-stability.sh` to inspect both certificates.
Use `sh tools/check-price-stability.sh all` to repeat the price edits
and isolated fits as well.
