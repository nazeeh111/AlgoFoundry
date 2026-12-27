# Learning which experiment to run next

[Weights](../model/trial-order.json) · [All four updates](../results/experiment-order/train.json) ·
[Independent replay](../results/experiment-order/clock-check.json) ·
[Minimum possible cost](trial-certificates.md) · [Transfer protocol](air-plan.md)

All 24 [orders of the four source families](centering-order.md) led
to the same final algorithm. The experiment bills varied by 1,527.
Can a model learn to order **individual experiments** so that one
can discover and prove an algorithm with fewer observations?

The first hypothesis was to ask first about proposals likely to
fail. We fitted a regularized Bernoulli model to 5,292 previously
purchased observations. In an exploratory check on twelve groups
of fifteen exposed tasks it used 297 trials. A deterministic shuffle
used 287 and a single feature used 257. These groups took the first
15 tasks at each of the first three scales of all four families.
This pilot motivated a change of objective. It carries no statistical
claim. Neither it nor the following 68 source groups is held out.

## What is being learned

The inner learner picks an algorithm from the existing [two-attempt
policy class](centering.md). A test discloses a single failure bit for
one task and proposal. Treat untested proposals as successes, find the
best algorithm under this lower bound, then consider each task. Offer
its first proposal if unresolved, its second if the first has already
failed and the second is unresolved, and nothing otherwise. Choose
the largest priority. Break ties in ascending digest order. On failure
refit. On success remove that offer. Stop when the offered set is empty.

The [certificate theorem](trial-certificates.md) explains why the
result, including the tie choice, agrees with observing all proposals.
At deployment the priorities can affect the work and the sequence of
hypotheses. They cannot change the final program or its quality. The
outer learner adjusts the priorities. Its objective is the number of
paid queries required to finish, summed over independent inner fits.

A feature vector describes how often the offered proposal occurs in
unpriced search schedules. Each schedule has two lists of 65,537
ordered pairs. The [extractor](../algofoundry/trial_priority.py)
counts occurrences as first and second choice, longest contiguous
components, appearances in both lists, ranks by count, proportions
and fragmentation. It also counts distinct proposals on the task.
There are 16 integer entries including a constant. They use ten
thousandths with downward rounding and integer square roots. The
priority is an exact integer dot product. The actor has no numerical
formula, task name, target answer, external program store or earlier
group feedback. The inner fitter uses four descriptors for its cut.

The final learned rule has just four nonzero coefficients. A smaller
menu generally raises priority. The other weights depend on overall
frequency, appearing first in both lists and occurring in either
position in both lists. The training system chose these weights
from a supplied set of features. Experiments can distinguish this
rule from its simpler first checkpoint.

## Direct updates

We used all 16,699 source outcomes, including prices previously
computed **only for auditing** the original fit. Using the smaller
5,292 figure for direct training would be incorrect. The [predictive
control](../results/experiment-order/fit.json) does use those 5,292.
A [full-data predictor](../results/experiment-order/controls.json)
receives all the labels too. The initial algorithm assignment, fit
objectives, data split and coding grammar are research choices.

At each update keep the previous vector $w$ as the starting point.
For each nonconstant axis $j$ try every integer $t$ in
$[-65536,65536]$ in

$$
  16384w + t\max(1,\lVert w\rVert_\infty)e_j.
$$

Minimize total charge across the prefix of groups. Prefer the current
weights if optimal. Otherwise prefer the widest constant interval of
minimum charge, the earlier axis, then the lower midpoint. Divide
by the common divisor. The changing prefix adds one entire source
family each time.

| Through | Tasks | Historical labels | Winning axis | Tick | Charge on prefix |
|---|---:|---:|---|---:|---:|
| Heat | 216 | 5,128 | Menu size | −32,769 | 572 |
| Aperture | 432 | 6,410 | In both lists | −2,484 | 910 |
| Wave | 624 | 15,434 | First in both lists | 931 | 1,644 |
| Fringe | 816 | 16,699 | Frequency | 120 | 1,970 |

Charges in successive rows cover different workloads. On the full
68-group source workload the deterministic shuffle used 2,295 trials.
The best single feature was decreasing menu size, with 2,082. The
final model used 1,970. The hindsight lower bound was 1,550.
The gap between final and initial charge is smaller than a single
pass over the complete training price table. There is no claim that
training paid for itself.

## Why successful experiments need no ordering in training

In the offline trainer all labels are already available. For one
fixed weight vector, suppose only the set of disclosed failures is
known. Compute the offers as if no successes had yet been paid for.
These are exactly the unresolved offers plus possibly already bought
successes. Past successes can neither change the optimistic fit nor
unlock a second proposal.

The next rejection, if any, is therefore the highest-priority true
failure in that set. All offered successes ahead of it must have
been bought by the time this rejection occurs. Include them in a
union, to count each only once. If there are no offered failures,
include all remaining successes and terminate. Induction over the
rejections proves that this procedure has exactly the cost of the
actual online run. The offline access to prices is essential.

On a line in weight space, each comparison is an integer affine
inequality with fixed tie handling. The ticks giving a particular
sequence of rejections form an interval, since at each step all
inequalities favoring its winning failure must hold. Step right
to the first tick where such a comparison changes. A successful
proposal avoided payment on a given step if it followed the chosen
failure in that order. Its unpaid set across the whole sequence is
the intersection of those half-lines, hence just one interval,
possibly empty. A terminally required success has empty unpaid set.
Add one charge per rejection and per distinct offered success, then
subtract each interval of nonpayment. A sweep gives the cost at
**every** tick. The [implementation](../algofoundry/trial_curves.py)
memoizes only failed subsets. The number of such subsets can still
grow exponentially.

The [second implementation](../verification/trial_queries.cpp)
executes one query at a time and preserves the entire order, including
successes. It bounds the interval on which **each** chosen query
outranks every other pending query. Its optimizer scans actions in
tie order and accumulates the cost of both sides of every split.
A separate [reader](../verification/trial_queries.py) reconstructs all
source prices and features. It checks every interval, choice, tie and
weight update. The two traversals needed 17,746 rejection sequences
and 134,930 complete query orders respectively. They covered
342,100,530 group and setting pairs, with 221,019 distinct lower-bound
fits. Settings need not give different policies. Counts of traversals
are not wall-clock speedups.

The [training clocks](../results/experiment-order/train-clock.json)
sum to 115.71 CPU seconds, including reading and pricing precompiled
schedules. Wall time was 3,917.58 seconds on a busy shared machine.
These costs exclude original calibration and compilation, earlier
studies, implementation and independent validation.

Use `sh tools/check-trial-training.sh` to replay all settings in C++17.
Append `train` to relearn the weights before replay. The control fits
are also checked by `sh tools/check-order.sh pilot`. Use
`sh tools/check-trial-proofs.sh` to verify the lower bound separately.
