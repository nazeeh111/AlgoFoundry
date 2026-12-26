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
