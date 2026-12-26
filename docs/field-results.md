# Does a policy trained on filters transfer to new instruments?

**None of the five registered criteria passed.** The final policy
found acceptable filters within two trials on 377 of 432 tasks.
The initial rule solved 362, the third checkpoint 376 and a width-two
beam 383. The application rewards earlier success. On that measure
the third checkpoint ties the final policy. A fixed first proposal
with only the learned retry weights does slightly better.

[Protocol](field-plan.md) ·
[Public revision](https://github.com/nazeeh111/AlgoFoundry/commit/a9835f1b69acbc6c37a9531bc0c77f8c52b756a2) ·
[Results for every controller](../results/fields/summary.json) ·
[Independent checks](../results/fields/audit.json) ·
[Full path and tie diagnostics](../results/field-effects.json)

## What was compared

An instrument sees noisy samples of an unrestricted field together
with redundant readings. One family measures a one-dimensional
diffusion at later times. The other uses integer aperture masks on
a rectangular image. Each has 72 instruments with three profiles
apiece. Two profiles estimate a half-field sum. The third changes
the target to a signed contrast and tightens the tolerance from 1%
to 0.2%. These equations were absent from the seven source families.
The action space and the prefix observations are shared. A tiny
24-case fixture exposed the domain definitions before registration.

Each program outputs an integer formula at the **same independently
certified minimum depth**. It gets credit for a first success and
for success by the second trial. Loss is the number of failures,
equivalently twice the case count minus the two success counts.
A correct first proposal costs zero in this metric. It still consumes
one submission. No method can buy extra trials by solving other cases
early. Methods also have the same maximum number of prefix expansions,
$2h-1$ for $h$ binary choices. The realized work differs.

## Candidate quality and search cost

| Controller | First | Within two | Failures | Submissions | Distinct prefixes |
|---|---:|---:|---:|---:|---:|
| Initial forecast | 353 | 362 | 149 | 511 | 2,504 |
| Stage one | 352 | 368 | 144 | 512 | 2,553 |
| Stage three | 352 | 376 | 136 | 512 | 2,581 |
| Final learned policy | 351 | 377 | 136 | 513 | 2,596 |
| Branch weights only | 351 | 362 | 151 | 513 | 2,511 |
| Retry weights only | 353 | 378 | 133 | 511 | 2,594 |
| Selected deletion | 350 | 375 | 139 | 514 | 2,615 |
| Binary feedback | 349 | 377 | 138 | 515 | 2,650 |
| Mixed feedback | 351 | 378 | 135 | 513 | 2,629 |
| Reversed direction | 349 | 366 | 149 | 515 | 2,545 |
| Retrieval, five neighbors | 341 | 364 | 159 | 523 | 2,560 |
| Discrepancy, evolutionary prior | 350 | 368 | 146 | 514 | 2,541 |
| PUCT, evolutionary prior | 350 | 353 | 161 | 514 | 2,395 |
| Frozen Qwen3-0.6B | 313 | 345 | 206 | 551 | 2,624 |
| Width two, next forecast | 383 | 383 | 98 | 481 | 4,320 |
| Width two, damped forecast | 381 | 381 | 102 | 483 | 4,320 |
| Two random paths | 46 | 83 | 735 | 818 | 3,790 |

The primary improves over the initial forecast by 13 failures. It
loses two first successes but recovers 26 filters after failure,
versus nine recoveries for the initial rule. The design lets a repair
use an observed failure and signed information from the submitted
formula. The beam instead expands two prefixes at each level after
the root. It keeps the two children with lowest predicted cost,
submitting them in that order at the end. None of its second
submissions rescues a failure. Its advantage is in the first proposal.

The next-forecast beam uses 1,724 more distinct prefixes than the
primary. Both stay inside the same per-task limits. CPU seconds
for the initial, primary and next-forecast beam are 1.621, 1.714
and 2.648. All three run after common geometry setup. These
measurements do not imply equal work or equal latency.

### The comparison that would have been easiest to overstate

| Domain | Initial failures | Trained failures | Improved cases | Regressions | One-sided block tail |
|---|---:|---:|---:|---:|---:|
| Heat | 50 | 48 | 2 | 0 | 1/4 |
| Aperture | 99 | 88 | 17 | 4 | 693/32,768 |
| Heat, signed contrast only | 20 | 20 | 0 | 0 | 1 |
| Aperture, signed contrast only | 39 | 39 | 4 | 3 | 5/8 |

For each opponent sum paired differences within each instrument.
Count all independent sign changes of these block sums with equal
weight. A positive contrast needs fewer failures and a one-sided tail
below 0.05. These finite-simulation tails assume exchangeable independent
signs. The pooled comparison with the initial rule gives approximately
0.0091. The protocol requires both separate families to pass. They
do not. No combined test or choice of a different checkpoint replaces
that decision.

* **Transfer** fails on heat, where only two instruments improve.
* **Accumulation** also fails because stage three ties the final
  policy in each family, with losses of 48 and 88.
* **Shift robustness** fails on both contrasts, where total savings
  over the initial controller are zero.
* **Superiority to search controls** and **superiority to all
  controllers** fail. The beam incurs 44 and 54 failures.

## What the frozen comparison establishes

The small third-party model is a pinned quantized Qwen3-0.6B run
locally on a constrained comparison of numeric options. It sees a
fixed text description and the same feature definitions on every
task. Each comparison is presented in both orders. The language
controller made 6,734 prompt calls using 258,658 suffix tokens.
The learned numeric model wins against this frozen controller on
both domains, with nominal tails $1/131072$ and
$180050743/1099511627776$. This is a comparison to one lightweight
digit-logit controller under fixed submission caps. It cannot be
extrapolated to general-purpose agents with broad coding or tool
access. The frozen model does not train the proposer and its
parameters are not redistributed here.

The [scheduling record](field-scheduling.md) describes intact batches,
unrounded comparisons and interruption handling. The original
[reader](../verification/field_panel.py) regenerated specifications,
motion of impulse responses, dual checks, exclusion trees, controller
decisions and the costs of every proposed formula. It checked
21,563 submissions across 41 controllers, 2,145 distinct task/path
pairs and 2,160 exact precision results. Its language-model check
starts at the recorded logits. Rerunning the neural inference
requires the separately pinned weights.

## Is the desired algorithm even in the grammar?

After the comparison closed, a second
[enumeration](../verification/field_effects.py) reconstructed all
36,288 adjacent-rounding continuations. It checks the measurement
equations by exact integer arithmetic. The unrestricted reference
problem is feasible on every task. Restricting the paths can make
it infeasible at that same depth.

| Family | All paths | Valid paths | Tasks with any | Exactly one | Beam solved | Primary solved |
|---|---:|---:|---:|---:|---:|---:|
| Heat | 18,144 | 1,062 | 194 | 59 | 194 | 193 |
| Aperture | 18,144 | 843 | 209 | 94 | 189 | 184 |
| Total | 36,288 | 1,905 | 403 | 153 | 383 | 377 |

Of the primary's 55 two-trial misses, 29 cannot be repaired by any
choice of weights that retains these paths. Twenty-six other missed
tasks have a valid continuation. The best beam already reaches the
heat ceiling. Across all 41 controllers the union of solved tasks is
397. That union is a diagnostic and could not be selected without
access to their results.

### Could a different training tie have helped?

In the **fixed reference section** there are 23,439 pairs
minimizing the historical loss. They are distinct from the full
46-weight learned model. Their overall field losses are 149 for
3,005 pairs, 150 for 14,424 and 151 for 6,010. All have loss 49 on
heat. No tie in this section can reach 136. Replaying the 639 full
omission retrainings instead gives 58 improvements, 478 ties and
103 regressions relative to the trained weights. The lowest loss is
132, at one deletion. The direction chosen by the best restored
historical score loses 138 on the fields. The originally chosen
positive-gap intervention loses 139.

These extra comparisons cost 10,125,648 tied policy/task evaluations
and 276,912 reference, restoration and omission policy/task evaluations,
with shared calculations on identical policies. The exhaustive
[diagnostic](../results/field-effects-time.json) consumed 29.16 CPU
seconds. No diagnostic selection was used in the registered comparison.

## Unknown precision

All five solvers found an exact minimum on all 432 tasks. The reference
depth must be discovered before the fixed-depth setup would be available
on a fresh input. The [volume guess](unknown-precision.md) was exact on
92 tasks. The policy response supplied the final winning numerator in
80 cases for each of the three guided solvers.

| Solver | Continuous child problems | Pivots | Formula proposals | CPU seconds |
|---|---:|---:|---:|---:|
| Ascending | 15,857 | 41,512 | 0 | 8.440 |
| Volume | 12,805 | 20,896 | 0 | 4.720 |
| Volume plus initial | 10,644 | 18,817 | 485 | 6.701 |
| Volume plus trained | 10,642 | 18,821 | 486 | 6.774 |
| Volume plus selected deletion | 10,637 | 18,821 | 486 | 6.769 |

The trained policy saves just two continuous children relative to the
initial rule and spends four more pivots. The volume-only solver was
faster on this panel. Times exclude the common initial real-valued
calculation and the independent proof check.


## Full replay and cost

The selected panel was fixed before discovery of the strongest
[reading results](read-results.md). Finishing the separate ascending
run reproduced every recorded decision and digit score in all 18
independently repeated batches, as well as the complete summary
and audit. The main selection used 6,734 prompts and 258,658
nonpadding suffix tokens. The additional calculation used 3,658
prompts and 141,288 suffix tokens. The first selection contains
21,563 submissions across the 41 agents. The independent reader
checked 2,160 depth proofs.

The [clock reconstruction](../results/field-clocks.json) gives
2,452.06 CPU seconds for language inference in the selected panel,
4.06 for its task setup, 1,543.41 plus 2.26 for the duplicate
panel segment, and 30.17 for eight recorded initializations
in both executions together. The complete ascending version alone
spent 2,384.94 CPU seconds in inference. It overlaps the preceding
totals and cannot be added to them. CPU charges use per-worker
clocks for concurrent batches. Wall times overlap as well. Interrupted
starts with no receipt add unmeasured cost. See the
[selection and restart history](field-scheduling.md) and
[all timings](../results/field-time).

Run `sh tools/check-fields.sh` to verify the archived trajectories,
summaries and charges. This reads saved logits. The `local` and
`effects` modes reproduce the 40 non-language agents and additional
diagnostics. The `frozen` mode takes the pinned GGUF path as its
second argument and repeats inference. The [registered protocol](field-plan.md)
gives the model name, format and exact checksum. No third-party model
weights are included in this repository.
