# Can the learned inverse design hard graph pairs?

The source tasks, controlled extension and selected weights are complete.
This document records the target design before implementing or measuring
the search. A later code freeze will seed all randomized arms. The
[graph proof](scan-graphs.md) is a researcher-designed construction.
We discovered while writing the proof that simply equalizing power sums
can leave a degree imbalance. All arms must account for the common padding
that restores uniform relay degrees. This correction precedes the panel.

## Task

At each k from 2 through 14, find a pair of integer histograms whose
first differing subset order is exactly k, with few vertices per graph
module. Use width parameter r from k through k+6. Require simple graphs
and the specified balanced wiring. Minimize 2r+2g. Charge the initial
r+2 vertices separately and prefer smaller r on a tie. Within one r use
a deterministic lexicographic tie break on the normalized signed vector.
A zero direction or a first differing order other than k is a failed
proposal. Reduce a nonzero direction to primitive integer form with first
nonzero entry positive. Multiply by the least positive scale making r
divide every index times multiplicity. Include the minimal common padding
from the graph proof. Evaluate this criterion independently of the
model's predicted order.

The source domain contains arrays of length five and the second round
synthesized examples up to length eight. The first six k values are
therefore mechanism checks. The seven cases k=8 through 14 require a
higher cancellation order than any training label. Graph topology and
the graph objective were absent from both fits. Equal-power examples,
the binomial baseline and the proof were anticipated. This is a transfer
test on a prescribed family, not a blind search over mathematical problems.

## Solvers and budgets

For each r enumerate all latent arrays of length r−k+1 with entries in
−3 through 3, exactly 960,799 attempts per k over all widths. Count
repeats, sign copies, zero inputs and failed inversions. Invert k times
using only the learned local equation. A linear kernel can compile the
actual two nonzero learned coefficients to solve in one site step.
A clipping bound rejects nonunique preimages at or beyond the bounds.
The target supplies k externally, so the inverse ignores a learned
stopping cap for every method. This prevents simply banning earlier
checkpoints by the requested k. Compare the initial, all five original
checkpoints, the largest-pool saturated checkpoint and the final
extended fit. Identical transition settings may reuse one trajectory,
with that fact explicitly disclosed. Include removing the learned
guards and the recurrence given by hand. A direct signed-vector
control uses each width's full budget on zero-sum random proposals.
A second autonomous optimizer is granted the analytic difference
operator. It may adapt larger latent integers to the validated
module cost. Use the same number of attempts and width schedule.
Also include the central binomial direction alone and a family of
different step sizes given by products of finite differences.

Report the number of valid proposals, best score as a function of
attempt count, CPU cost, search overhead and every winning vector.
Use a single worker for each measurement. No comparison of runtime
or labels implies equal prior information. In particular a hand-coded
difference solver should match all candidates of the learned linear
solver. The stronger optimizer may win.

## Verification

Freeze the program and weights before target generation. For the
strongest distinct winners, reconstruct the exact ordinary unweighted
graphs at one, two and three modules. Check simple edges, degree,
bipartition, connectivity, all within-type neighbor counts and exact
witness size and amplitude. Compare the degree restriction to the
proof. Run the generic smallest-witness solver on small raw graphs and
additional reduced presentations when practical. Track any bounds on
the number of larger cases examined. Use an independent implementation
to check histogram constraints, counts and witness costs. The search
is finite. A better example than the binomial baseline is not a proof
of global optimality or first discovery.
